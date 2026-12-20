import json
import os
import requests
from graph import run_graph


MEMORY_FILE = "chat_history.json"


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


# MAIN CHATBOT
def chatbot():

    print("\n========== LOCAL SQL CHATBOT WITH LANGGRAPH ==========")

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

        # PROCESS QUESTION
        try:

            # Send conversation history to LangGraph
            final_answer = run_graph(
                question,
                history,
                temperature,
                memory_depth
            )

            print("\nChatbot:", final_answer)

            # SAVE USER QUESTION
            history.append({
                "role": "user",
                "content": question
            })

            # SAVE AI RESPONSE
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