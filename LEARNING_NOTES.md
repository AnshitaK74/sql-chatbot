
# Learning Notes – Local SQL Chatbot

## 1. What I learned

- How to run a local LLM using Ollama.
- How to communicate with Ollama through its HTTP API using Python Requests.
- How to design a prompt that instructs a model to generate SQL.
- How to connect a language model with a SQLite database.
- How to execute SQL queries and return results to the model.
- How to maintain conversation history using JSON.
- How temperature affects model response generation.
- How to validate SQL queries and use read-only database access.

## 2. What broke during development

- The model sometimes generated explanations along with SQL queries.
- SQL extraction initially failed when the response contained additional text.
- Some generated SQL queries produced syntax errors.
- The model occasionally attempted another query instead of explaining the database result.
- Conversation context needed to be managed to avoid sending too much history.

## 3. How I addressed these issues

- Improved the prompt to request a structured ACTION and QUERY format.
- Added Python logic to extract SQL from the model response.
- Added validation to allow only SELECT or WITH queries and reject multiple statements.
- Implemented one SQL correction attempt when a database syntax error occurs.
- Added persistent JSON conversation history and a configurable context window.
- Used a read-only SQLite connection and authorizer to prevent database modifications.

## 4. What surprised me

The model could generate SQL queries from ordinary questions without requiring the user to know SQL.

I also learned that a model generating a query does not guarantee that the query is correct. The application needs validation, execution, and error handling.

## 5. What worked

- Local Gemma model execution through Ollama.
- Database creation and sample data insertion.
- Natural-language questions converted into SQL.
- SQL execution and natural-language result explanation.
- Persistent conversation history.
- Configurable temperature and memory depth.

## 6. What I would improve next

- Add automatic conversation summarization.
- Improve SQL parsing and validation.
- Add more database tables and sample data.
- Compare different model sizes and quantizations.
- Measure response latency and memory usage.
- Improve SQL error correction and testing.
