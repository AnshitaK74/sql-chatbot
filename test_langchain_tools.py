from langchain_ollama import ChatOllama
from langchain.tools import tool

@tool
def get_total_revenue():
    """Get the total revenue from the orders database."""
    return "190000"

llm = ChatOllama(
    model="qwen2.5:3b",
    temperature=0.2
)

llm_with_tools = llm.bind_tools([get_total_revenue])

response = llm_with_tools.invoke(
    "What is the total revenue? Use the database tool."
)

print("AI tool calls:", response.tool_calls)
print("AI response:", response.content)