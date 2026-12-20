


from langchain_ollama import ChatOllama
from langchain.tools import tool
from langchain_core.messages import HumanMessage, ToolMessage
from database import execute_sql


@tool
def run_sql_query(query: str):
    """Execute a read-only SQL query on the sales database and return the actual results. Only SELECT queries are allowed."""

    result = execute_sql(query)
    return str(result)


llm = ChatOllama(
    model="qwen2.5:3b",
    temperature=0.2
)

llm_with_tools = llm.bind_tools([run_sql_query])

question = "What is the total revenue from all orders?"

messages = [HumanMessage(content=question)]

# Ask AI to decide whether to call the SQL tool
response = llm_with_tools.invoke(messages)

messages.append(response)

# Execute the AI-generated tool call
for tool_call in response.tool_calls:

    if tool_call["name"] == "run_sql_query":

        query = tool_call["args"]["query"]

        print("AI generated SQL:", query)

        result = run_sql_query.invoke({"query": query})

        print("Database result:", result)

        # Send actual database result back to AI
        messages.append(
            ToolMessage(
                content=str(result),
                tool_call_id=tool_call["id"]
            )
        )

# AI generates final response using database result
final_response = llm_with_tools.invoke(messages)

print("\nFinal AI answer:", final_response.content)
