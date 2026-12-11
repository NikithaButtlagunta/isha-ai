from rag import search_documents


query = "Where is Python commonly used?"

result = search_documents(query)

print("Query:")
print(query)

print("\nRetrieved information:")
print(result)
