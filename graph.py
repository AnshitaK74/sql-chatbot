import requests
import re
import json
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from database import execute_sql


MODEL = "gemma3n:e2b"
OLLAMA_URL = "http://localhost:11434/api/chat"


SYSTEM_PROMPT = """
You are a local SQL assistant.

You can answer questions about this SQLite database.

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

Rules:
1. If the question requires database information, generate SQL.
2. Only generate SELECT queries.
3. Never generate INSERT, UPDATE, DELETE, DROP, or other modification queries.
4. Do not invent database results.

For database questions, use this exact format:

ACTION: SQL
QUERY: SELECT ...

For general questions, use this format:

ACTION: ANSWER
ANSWER: Your answer
"""


class ChatState(TypedDict, total=False):
    question: str
    history: list
    temperature: float
    memory_depth: int
    action: str
    sql: str
    result: str
    final_answer: str
    error: str
    retry_count: int


def ask_gemma(messages, temperature):
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": MODEL,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_ctx": 2048
            }
        },
        timeout=180
    )

    response.raise_for_status()
    return response.json()["message"]["content"]


def extract_sql(answer):
    match = re.search(
        r"QUERY:\s*(.*)",
        answer,
        re.IGNORECASE
    )

    if not match:
        return ""

    query = match.group(1).strip()
    query = query.replace("```sql", "").replace("```", "").strip()

    return query


def validate_sql(query):
    query = query.strip()

    if not query:
        return False, "No SQL query was generated."

    if not re.match(r"^(SELECT|WITH)\b", query, re.IGNORECASE):
        return False, "Only SELECT queries are allowed."

    cleaned_query = query.rstrip(";").strip()

    if ";" in cleaned_query:
        return False, "Multiple SQL statements are not allowed."

    return True, ""


# NODE 1: Gemma understands the user's question
def generate_query(state):
    history = state.get("history", [])
    memory_depth = state.get("memory_depth", 10)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]

    messages.extend(history[-memory_depth:])

    messages.append({
        "role": "user",
        "content": state["question"]
    })

    answer = ask_gemma(
        messages,
        state.get("temperature", 0.2)
    )

    if "ACTION: SQL" in answer.upper():
        return {
            "action": "SQL",
            "sql": extract_sql(answer),
            "error": "",
            "retry_count": 0
        }

    normal_answer = answer

    if "ANSWER:" in answer:
        normal_answer = answer.split("ANSWER:", 1)[1].strip()

    return {
        "action": "ANSWER",
        "final_answer": normal_answer
    }


# NODE 2: Check whether the SQL query is safe
def validate_query(state):
    valid, error = validate_sql(state.get("sql", ""))

    if not valid:
        return {"error": error}

    return {"error": ""}


# NODE 3: Execute SQL using Python and SQLite
def execute_query(state):
    result = execute_sql(state["sql"])

    result_text = json.dumps(result, default=str)

    if result_text.startswith('"SQL Error:'):
        return {
            "result": result_text,
            "error": result_text
        }

    return {
        "result": result_text,
        "error": ""
    }


# NODE 4: Ask Gemma to correct a failed SQL query
def retry_query(state):
    messages = [
        {
            "role": "system",
            "content": """
            Correct the SQL query using the database schema.
            Generate only one SELECT query.
            Reply in this exact format:

            QUERY: SELECT ...
            """
        },
        {
            "role": "user",
            "content": f"""
            Original question: {state['question']}

            Previous SQL: {state.get('sql', '')}

            Error: {state.get('error', '')}

            Generate a corrected SELECT query.
            """
        }
    ]

    answer = ask_gemma(
        messages,
        state.get("temperature", 0.2)
    )

    corrected_sql = extract_sql(answer)

    return {
        "sql": corrected_sql,
        "retry_count": state.get("retry_count", 0) + 1,
        "error": ""
    }


# NODE 5: Gemma generates the final answer
def generate_response(state):
    messages = [
        {
            "role": "system",
            "content": """
            You are a helpful data assistant.
            Answer the user's question using only the database result.
            Explain the result in simple language.
            Do not invent information.
            """
        },
        {
            "role": "user",
            "content": f"""
            User question: {state['question']}

            SQL query: {state.get('sql', '')}

            Database result: {state.get('result', '')}

            Give the final answer.
            """
        }
    ]

    answer = ask_gemma(
        messages,
        state.get("temperature", 0.2)
    )

    return {"final_answer": answer}


# NODE 6: Return an error if the query still fails
def finish_error(state):
    return {
        "final_answer": (
            "I could not complete this database query. "
            + state.get("error", "Please try another question.")
        )
    }


# ROUTING: Decide what happens after Gemma responds
def route_after_generation(state):
    if state.get("action") == "SQL":
        return "validate_query"

    return END


# ROUTING: Decide what happens after SQL validation
def route_after_validation(state):
    if state.get("error"):
        if state.get("retry_count", 0) < 1:
            return "retry_query"
        return "finish_error"

    return "execute_query"


# ROUTING: Decide what happens after SQL execution
def route_after_execution(state):
    if state.get("error"):
        if state.get("retry_count", 0) < 1:
            return "retry_query"
        return "finish_error"

    return "generate_response"


# BUILD THE LANGGRAPH WORKFLOW
workflow = StateGraph(ChatState)

workflow.add_node("generate_query", generate_query)
workflow.add_node("validate_query", validate_query)
workflow.add_node("execute_query", execute_query)
workflow.add_node("retry_query", retry_query)
workflow.add_node("generate_response", generate_response)
workflow.add_node("finish_error", finish_error)

workflow.add_edge(START, "generate_query")

workflow.add_conditional_edges(
    "generate_query",
    route_after_generation,
    {
        "validate_query": "validate_query",
        END: END
    }
)

workflow.add_conditional_edges(
    "validate_query",
    route_after_validation,
    {
        "execute_query": "execute_query",
        "retry_query": "retry_query",
        "finish_error": "finish_error"
    }
)

workflow.add_conditional_edges(
    "execute_query",
    route_after_execution,
    {
        "generate_response": "generate_response",
        "retry_query": "retry_query",
        "finish_error": "finish_error"
    }
)

workflow.add_edge("retry_query", "validate_query")
workflow.add_edge("generate_response", END)
workflow.add_edge("finish_error", END)

app = workflow.compile()


# FUNCTION CALLED BY MAIN.PY
def run_graph(question, history, temperature, memory_depth):
    result = app.invoke({
        "question": question,
        "history": history,
        "temperature": temperature,
        "memory_depth": memory_depth,
        "retry_count": 0
    })

    return result["final_answer"]