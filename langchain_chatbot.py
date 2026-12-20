import json
from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from database import execute_sql

MODEL = "gemma3n:e2b"
HISTORY_FILE = "chat_history.json"
MEMORY_DEPTH = 10
MAX_SQL_ATTEMPTS = 3

llm = ChatOllama(
    model=MODEL,
    temperature=0.2
)

DATABASE_SCHEMA = """
SQLite database:

customers:
- customer_id
- name
- city

orders:
- order_id
- customer_id
- product
- amount
- order_date

Relationship:
orders.customer_id = customers.customer_id
"""


def load_history():
    try:
        with open(HISTORY_FILE, "r") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_history(history):
    with open(HISTORY_FILE, "w") as file:
        json.dump(history, file, indent=2)


def get_history_messages(history):
    messages = []

    for item in history[-MEMORY_DEPTH * 2:]:
        if item["role"] == "user":
            messages.append(HumanMessage(content=item["content"]))
        elif item["role"] == "assistant":
            messages.append(AIMessage(content=item["content"]))

    return messages


def parse_json_response(response):
    text = response.content.strip()

    # First, try the required JSON format.
    if text.startswith("```"):
        text = text.split("\n", 1)[-1]
        text = text.rsplit("```", 1)[0].strip()

    start = text.find("{")
    end = text.rfind("}")

    if start != -1 and end != -1:
        try:
            return json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            pass

    # Also support Gemma's ACTION / QUERY format.
    lines = [line.strip() for line in response.content.splitlines()]

    for i, line in enumerate(lines):
        if line.upper() == "ACTION: SQL":
            for query_line in lines[i + 1:]:
                if query_line.upper().startswith("QUERY:"):
                    query = query_line.split(":", 1)[1].strip()
                    return {
                        "action": "tool",
                        "tool": "execute_sql",
                        "query": query
                    }

        if line.upper() == "ACTION: ANSWER":
            for answer_line in lines[i + 1:]:
                if answer_line.upper().startswith("ANSWER:"):
                    return {
                        "action": "answer",
                        "answer": answer_line.split(":", 1)[1].strip()
                    }

    raise ValueError("Gemma returned an unsupported response format.")


def ask_gemma_to_decide(question, history, correction=None):

    # Stage 1: Let Gemma classify the question.
    if not correction:
        classifier_prompt = """
Classify the user's question into exactly one category.

DATABASE: The question needs information from the customers or orders SQLite database.
GENERAL: The question can be answered without that database.

Reply with exactly one word: DATABASE or GENERAL.
Do not explain.
"""

        classification = llm.invoke([
            SystemMessage(content=classifier_prompt),
            HumanMessage(content=question)
        ]).content.strip().upper()

        print("\\n[Gemma classification]", classification)

        # Stage 2A: General questions never execute SQL.
        if classification.splitlines()[0].strip() == "GENERAL":
            general_messages = [
                SystemMessage(content="Answer the user's question clearly and naturally. Do not generate SQL."),
                *get_history_messages(history),
                HumanMessage(content=question)
            ]
            response = llm.invoke(general_messages)
            return {
                "action": "answer",
                "answer": response.content.strip()
            }

        # Fail safely if classification is unclear.
        if classification.splitlines()[0].strip() != "DATABASE":
            return {
                "action": "answer",
                "answer": "I could not determine whether this question needs database access. Please rephrase it."
            }

    # Stage 2B: Generate SQL only for database questions.
    system_prompt = f"""
You are an AI assistant that generates read-only SQL for SQLite.

{DATABASE_SCHEMA}

For questions about customers and orders, generate one SQL SELECT query.

Return exactly:
ACTION: SQL
QUERY: SELECT ...

Rules:
- Use only the supplied tables and columns.
- Only generate read-only SELECT queries.
- Never generate INSERT, UPDATE, DELETE, DROP, ALTER or other modifications.
- If the user asks to modify or delete data, refuse using:
  ACTION: ANSWER
  ANSWER: I can only read database information. I cannot modify or delete records.
- Never invent database results.
- Do not include an answer before the SQL request.
"""

    if correction:
        system_prompt += f"""

The previous SQL query failed with this error:
{correction}

Generate a corrected read-only SQL query.
Return the SQL action format only.
"""

    response = llm.invoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=question)
    ])

    print("\\nDEBUG - RAW GEMMA RESPONSE:")
    print(repr(response.content))

    return parse_json_response(response)


def answer_with_database_result(question, result):

    messages = [
        SystemMessage(content="""
You are a helpful AI assistant.

Answer the user's question using only the supplied database result.

Rules:
- Do not invent information.
- Do not generate another SQL query.
- Explain the result clearly and naturally.
"""),
        HumanMessage(content=(
            f"User question: {question}\n"
            f"Database result: {result}\n"
            "Give the final answer."
        ))
    ]

    response = llm.invoke(messages)
    return response.content.strip()


def ask_ai(question, history):

    action = ask_gemma_to_decide(question, history)

    if action.get("action") == "answer":
        return action.get("answer", "I could not generate an answer.")

    if action.get("action") != "tool":
        return "I could not understand Gemma's requested action. Please try again."

    if action.get("tool") != "execute_sql":
        return "Gemma requested an unknown tool."

    query = action.get("query", "").strip()

    for attempt in range(MAX_SQL_ATTEMPTS):

        if not query:
            return "Gemma did not generate an SQL query."

        if ";" in query.rstrip(";"):
            return "Only one SQL query is allowed at a time."

        if not query.upper().startswith(("SELECT", "WITH")):
            return "Only read-only SELECT queries are allowed."

        print("\n[Gemma requested SQL tool]")
        print("[SQL]", query)

        result = execute_sql(query)

        if isinstance(result, str) and (
            result.startswith("Error:") or
            result.startswith("SQL Error:")
        ):
            print("[SQL error]", result)

            if attempt == MAX_SQL_ATTEMPTS - 1:
                return "The SQL query failed after multiple attempts: " + result

            action = ask_gemma_to_decide(
                question,
                history,
                correction=result
            )

            if action.get("action") != "tool":
                return "Gemma could not correct the SQL query."

            if action.get("tool") != "execute_sql":
                return "Gemma requested an unknown tool."

            query = action.get("query", "").strip()
            continue

        print("[Database result]", result)

        return answer_with_database_result(question, result)

    return "Unable to complete the database request."


def main():

    history = load_history()

    print("\nLocal AI SQL Chatbot")
    print("Model: Gemma 3n E2B")
    print("Framework: LangChain ChatOllama")
    print("Database: SQLite")
    print("Memory depth:", MEMORY_DEPTH)
    print("Type 'exit' to quit.")
    print("Type 'clear' to clear conversation history.\n")

    while True:

        question = input("You: ").strip()

        if question.lower() == "exit":
            print("Goodbye!")
            break

        if question.lower() == "clear":
            history = []
            save_history(history)
            print("Conversation history cleared.")
            continue

        if not question:
            continue

        try:
            answer = ask_ai(question, history)

            print("\nGemma:", answer, "\n")

            history.append({
                "role": "user",
                "content": question
            })

            history.append({
                "role": "assistant",
                "content": str(answer)
            })

            save_history(history)

        except Exception as error:
            print("Error:", error)


if __name__ == "__main__":
    main()
