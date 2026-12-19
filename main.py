

import requests
import json
import os
import re
import sqlite3
from database import execute_sql

# MODEL CONFIGURATION
MODEL = "gemma3n:e2b"
OLLAMA_URL = "http://localhost:11434/api/chat"
MEMORY_FILE = "chat_history.json"

SYSTEM_PROMPT = """
You are a SQL database assistant.

Database tables:

customers:
customer_id, name, city

orders:
order_id, customer_id, product, amount, order_date

For every question:
1. Decide whether database information is needed.
2. If needed, generate a SQL SELECT query.
3. If not needed, answer normally.

For database questions, respond ONLY in this format:

ACTION: SQL
QUERY: SELECT ...

For normal questions, respond ONLY:

ACTION: ANSWER
ANSWER: your response

Only generate SELECT queries.
Do not invent database results.
Do not include explanations alongside SQL queries.
"""


# LOAD PREVIOUS CONVERSATION
def load_memory():
    if os.path.exists(MEMORY_FILE):
        try:
            with open(MEMORY_FILE, "r") as file:
                return json.load(file)
        except (json.JSONDecodeError, OSError):
            return []

    return []


# SAVE CONVERSATION
def save_memory(messages):
    with open(MEMORY_FILE, "w") as file:
        json.dump(messages, file, indent=4)


# EXTRACT SQL FROM GEMMA RESPONSE
def extract_sql(answer):

    match = re.search(
        r"QUERY:\s*(.*)",
        answer,
        re.IGNORECASE | re.DOTALL
    )

    if not match:
        return None

    query = match.group(1).strip()

    # Remove Markdown code fences
    query = query.replace("```sql", "")
    query = query.replace("```SQL", "")
    query = query.replace("```", "").strip()

    # Keep only the first SQL statement
    query = query.split(";")[0].strip()

    return query + ";"


# ADDITIONAL SQL VALIDATION
def validate_sql(query):

    if not query:
        return False

    cleaned = query.strip()

    if not re.match(r"^(SELECT|WITH)\b", cleaned, re.IGNORECASE):
        return False

    # Reject multiple SQL statements
    without_final_semicolon = cleaned.rstrip().rstrip(";")

    if ";" in without_final_semicolon:
        return False

    return True


# CALL LOCAL GEMMA MODEL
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


# CREATE MODEL CONTEXT
def get_context(history, memory_depth):

    recent_messages = history[-memory_depth:]

    return [
        {"role": "system", "content": SYSTEM_PROMPT}
    ] + recent_messages


# EXECUTE SQL WITH ONE RETRY
def run_sql_with_retry(query, history, temperature, memory_depth):

    if not validate_sql(query):
        return "Error: Only a single SELECT or WITH query is allowed."

    result = execute_sql(query)

    if isinstance(result, str) and result.startswith("SQL Error:"):

        print("\nSQL error:", result)
        print("Asking Gemma to correct the query...")

        correction_context = get_context(history, memory_depth)

        correction_context.append({
            "role": "user",
            "content": (
                "Your SQL query failed with this error: "
                + result
                + "\nGenerate a corrected SELECT query only, "
                "using this format:\nACTION: SQL\nQUERY: SELECT ..."
            )
        })

        corrected_answer = ask_gemma(
            correction_context,
            temperature
        )

        print("\nCorrected response:", corrected_answer)

        corrected_query = extract_sql(corrected_answer)

        if not validate_sql(corrected_query):
            return "Error: Gemma did not generate a valid SELECT query."

        result = execute_sql(corrected_query)

    return result


# MAIN CHATBOT
def chatbot():

    print("\n========== LOCAL SQL CHATBOT ==========")

    # CREATIVITY SETTING
    try:
        temperature = float(
            input("Choose creativity (0.2 = focused, 0.8 = creative): ")
        )

        temperature = max(0.0, min(1.0, temperature))

    except ValueError:
        temperature = 0.2

    # MEMORY DEPTH SETTING
    try:
        memory_depth = int(
            input("Choose memory depth (e.g. 10): ")
        )

        memory_depth = max(2, min(30, memory_depth))

    except ValueError:
        memory_depth = 10

    # LOAD MEMORY
    history = load_memory()

    print("\nPrevious conversation loaded:", len(history), "messages")

    print("\nAsk questions about customers and orders.")
    print("Type 'exit' to quit.")
    print("Type 'clear' to erase saved conversation.\n")

    while True:

        question = input("You: ").strip()

        if not question:
            continue

        # EXIT
        if question.lower() == "exit":

            save_memory(history)

            print("Conversation saved. Chatbot closed.")

            break

        # CLEAR MEMORY
        if question.lower() == "clear":

            history = []

            save_memory(history)

            print("Conversation memory cleared.")

            continue

        # SAVE USER QUESTION
        history.append({
            "role": "user",
            "content": question
        })

        try:

            context = get_context(history, memory_depth)

            # ASK GEMMA
            answer = ask_gemma(context, temperature)

            print("\nGemma:", answer)

            history.append({
                "role": "assistant",
                "content": answer
            })

            # CHECK FOR SQL ACTION
            if "ACTION: SQL" in answer:

                query = extract_sql(answer)

                if not validate_sql(query):

                    print("\nInvalid SQL query. Only SELECT is allowed.")

                    save_memory(history)

                    continue

                # EXECUTE QUERY
                result = run_sql_with_retry(
                    query,
                    history,
                    temperature,
                    memory_depth
                )

                print("\nSQL Result:", result)

                # SEND RESULTS BACK TO GEMMA
                history.append({
                    "role": "user",
                    "content": (
                        "DATABASE TOOL RESULT:\n"
                        + str(result)
                        + "\nExplain this result in simple language. "
                        "Do not generate another SQL query."
                    )
                })

                final_context = get_context(
                    history,
                    memory_depth
                )

                final_answer = ask_gemma(
                    final_context,
                    temperature
                )

                print("\nChatbot:", final_answer)

                history.append({
                    "role": "assistant",
                    "content": final_answer
                })

            # SAVE AFTER EACH EXCHANGE
            save_memory(history)

        except requests.exceptions.RequestException as error:

            print("\nOllama connection error:", error)

            save_memory(history)

        except Exception as error:

            print("\nError:", error)

            save_memory(history)


if __name__ == "__main__":
    chatbot()
