

import json
from langchain_ollama import ChatOllama
from langchain_core.messages import SystemMessage, HumanMessage
from database import execute_sql

MODEL = "gemma3n:e2b"
HISTORY_FILE = "chat_history.json"
MEMORY_DEPTH = 10

llm = ChatOllama(
    model=MODEL,
    temperature=0.2
)

sql_prompt = """
You are a local SQL database assistant.

Database schema:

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

When the user asks about database information:
1. Generate one valid SQLite SELECT query.
2. Return it in exactly this format:

ACTION: SQL
QUERY: SELECT ...

For general questions that do not need database information, use:

ACTION: ANSWER
ANSWER: your response

Never generate INSERT, UPDATE, DELETE, DROP or other modification queries.
Only use the available tables and columns.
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


def ask_ai(question, history):
    messages = [SystemMessage(content=sql_prompt)]

    for item in history[-MEMORY_DEPTH:]:
        if item["role"] == "user":
            messages.append(HumanMessage(content=item["content"]))
        elif item["role"] == "assistant":
            messages.append(HumanMessage(
                content="Previous assistant answer: " + item["content"]
            ))

    messages.append(HumanMessage(content=question))

    response = llm.invoke(messages)
    ai_text = response.content.strip()

    if "ACTION: ANSWER" in ai_text:
        return ai_text.split("ANSWER:", 1)[-1].strip()

    if "ACTION: SQL" not in ai_text or "QUERY:" not in ai_text:
        return "I could not generate a valid database query. Please try again."

    query = ai_text.split("QUERY:", 1)[1].strip()
    query = query.split("```")[0].strip()

    if ";" in query.rstrip(";"):
        return "Only one SQL query is allowed at a time."

    result = execute_sql(query)

    if isinstance(result, str) and result.startswith("Error:"):
        return result

    if isinstance(result, str) and result.startswith("SQL Error:"):
        return result

    final_prompt = [
        SystemMessage(content=(
            "You are a helpful assistant. Answer the user's question "
            "using only the database result provided. Do not invent data."
        )),
        HumanMessage(content=(
            f"User question: {question}\n"
            f"Database result: {result}\n"
            "Give a simple, clear answer."
        ))
    ]

    final_response = llm.invoke(final_prompt)
    return final_response.content.strip()


def main():
    history = load_history()

    print("\nLocal AI SQL Chatbot")
    print("Model: Gemma 3n")
    print("Framework: LangChain")
    print("Database: SQLite")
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

            history.append({"role": "user", "content": question})
            history.append({"role": "assistant", "content": str(answer)})
            save_history(history)

        except Exception as error:
            print("Error:", error)


if __name__ == "__main__":
    main()
