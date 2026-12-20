
# Local SQL Chatbot using Gemma 3n and LangChain

## Project Overview

A locally running AI-powered SQL chatbot that answers questions about data stored in a SQLite database.

It uses Google's Gemma 3n E2B model through Ollama and LangChain. The model understands user questions, generates SQL SELECT queries when database information is required, and explains database results in natural language.

All AI inference runs locally.

## Technologies

- Python
- LangChain
- Ollama
- Gemma 3n E2B
- SQLite
- JSON

## Architecture

1. User enters a question.
2. LangChain sends the question to Gemma through Ollama.
3. Gemma decides whether database information is required.
4. For database questions, Gemma generates a SQL SELECT query.
5. Python extracts the query and sends it to the database execution function.
6. SQLite executes the query and returns the result.
7. LangChain sends the result back to Gemma.
8. Gemma generates a natural-language answer.

For general questions, Gemma responds directly without querying the database.

## Database

The SQLite database contains two tables:

- Customers: customer ID, name and city.
- Orders: order ID, customer ID, product, amount and order date.

## Project Structure

- `langchain_chatbot.py` – Main chatbot application.
- `database.py` – Database creation and read-only SQL execution.
- `README.md` – Project documentation.

## Setup

### 1. Install Ollama

Download Ollama from https://ollama.com

### 2. Download the Gemma model

```bash
ollama pull gemma3n:e2b
```

### 3. Create and activate a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install dependencies

```bash
pip install langchain langchain-ollama ollama
```

### 5. Create the database

```bash
python database.py
```

### 6. Run the chatbot

Make sure Ollama is running, then execute:

```bash
python langchain_chatbot.py
```

## Features

- Local AI inference using Gemma 3n.
- LangChain-based model interaction.
- Natural-language-to-SQL generation.
- SQLite database integration.
- Read-only SQL execution.
- Persistent conversation history.
- Natural-language responses based on database results.

## Safety

The database execution function uses a read-only connection and restricts SQL operations to prevent database modifications.

## Limitations

- Uses a small sample SQLite database.
- SQL generation depends on the local language model.
- The model uses text-based SQL generation rather than native tool calling.
- Response quality depends on the model and available hardware.


video: [https://drive.google.com/file/d/1o-CXDHdRMKk3ybmAn-iELtG2rvjIcmei/view?usp=share_link]
