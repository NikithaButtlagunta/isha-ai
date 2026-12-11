from vector_store import get_vector_store


vector_store = get_vector_store()
query = "Where is Python commonly used?"

results = vector_store.similarity_search(
    query,
    k=2
)


print(f"Query: {query}\n")

for index, result in enumerate(results, start=1):
    print(f"Result {index}")
    print(f"Source: {result.metadata['source']}")
    print(f"Chunk: {result.metadata['chunk_id']}")
    print(result.page_content)
    print("-" * 60)