from model import get_model
from langchain_core.messages import HumanMessage


model = get_model()

response = model.invoke([
    HumanMessage(content="What is 25 * 4?")
])

print("CONTENT:")
print(response.content)

print("\nTOOL CALLS:")
print(response.tool_calls)

print("\nFULL RESPONSE:")
print(response)