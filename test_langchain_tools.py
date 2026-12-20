from langchain_ollama import ChatOllama
from langchain.tools import tool
from langchain_core.messages import HumanMessage, ToolMessage
from database import execute_sql


@tool
def run_sql_query(query: str):
    """Execute a read-only SQL query on the sales database and return actual query results."""
    return str(execute_sql(query))


llm = ChatOllama(
    model="qwen2.5:3b",
    temperature=0.2
)

llm_with_tools = llm.bind_tools([run_sql_query])

question = "What is the total revenue from all orders?"

messages = [HumanMessage(content=question)]

response = llm_with_tools.invoke(messages)
messages.append(response)

if not response.tool_calls:
    print("AI did not request the SQL tool.")
    print(response.content)
else:
    for tool_call in response.tool_calls:
        if tool_call["name"] == "run_sql_query":
            query = tool_call["args"]["query"]

            print("AI generated SQL:", query)

            result = run_sql_query.invoke({"query": query})

            print("Actual database result:", result)

            messages.append(
                ToolMessage(
                    content=str(result),
                    tool_call_id=tool_call["id"]
                )
            )

    final_response = llm_with_tools.invoke(messages)
    print("\nFinal AI answer:", final_response.content)
