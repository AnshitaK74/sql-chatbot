
# Local SQL Chatbot using Gemma 3n E2B

## Project Overview

This project is a locally running AI-powered SQL chatbot. It uses Google's Gemma 3n E2B model through Ollama to answer natural-language questions about data stored in a SQLite database.

The chatbot converts user questions into SQL queries, executes them against the database, and explains the results in natural language.

No paid or cloud AI services are used for inference.

## Hardware

- Device: MacBook
- Chip: Apple M1
- Memory: 8 GB unified memory
- Model: Gemma 3n E2B
- Runtime: Ollama

The 8 GB memory constraint influenced the choice to use a small local model and a limited context window.

## Technologies

- Python
- Ollama
- Gemma 3n E2B
- SQLite
- Requests
- JSON

## Architecture

1. User enters a natural-language question.
2. Gemma determines whether database information is needed.
3. If needed, Gemma generates a SQL SELECT query.
4. Python extracts and validates the query.
5. SQLite executes the query.
6. Python sends the database result back to Gemma.
7. Gemma generates a natural-language response.

## Database

The project uses SQLite with two tables.

### Customers

| customer_id | name | city |
|---|---|---|
| 1 | Aarav | Mumbai |
| 2 | Priya | Delhi |
| 3 | Rahul | Bangalore |
| 4 | Neha | Mumbai |
| 5 | Riya | Pune |

### Orders

The orders table contains seven sample records with customer IDs, products, amounts, and order dates.

## Project Structure

- main.py: Chatbot and conversation logic.
- database.py: Database creation and SQL execution.
- sales.db: SQLite database.
- chat_history.json: Saved conversation history.
- README.md: Project documentation.

## Setup

### 1. Install Ollama

Download Ollama from:

https://ollama.com

### 2. Download Gemma

```bash
ollama pull gemma3n:e2b
```

### 3. Create a Python virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### 4. Install dependencies

```bash
pip install requests
```

### 5. Create the database

```bash
python database.py
```

### 6. Run the chatbot

Make sure Ollama is running, then execute:

```bash
python main.py
```

## Features

- Local LLM inference.
- Natural-language-to-SQL generation.
- SQLite database integration.
- Read-only SQL execution.
- Persistent conversation history.
- Adjustable model temperature.
- Adjustable conversation memory depth.
- Basic SQL error correction and retry.

## Safety

The application uses a read-only SQLite connection and an SQLite authorizer to block database modification operations.

The application also checks that generated queries begin with SELECT or WITH and rejects multiple statements.

## Limitations

- Uses a small sample database.
- SQL generation may occasionally be incorrect.
- Memory uses a rolling message window rather than automatic summarization.
- SQL correction is limited to one retry.
- Model response quality depends on the local model and available hardware.
