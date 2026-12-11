from vector_store import get_vector_store


def retrieve_context(query, k=2):
    vector_store = get_vector_store()

    results = vector_store.similarity_search(
        query,
        k=k
    )

    context_parts = []

    for result in results:
        context_parts.append(
            f"Source: {result.metadata['source']}\n"
            f"{result.page_content}"
        )

    return "\n\n".join(context_parts)


def search_documents(query: str):
    """
    Search the user's documents and return relevant information.
    """

    context = retrieve_context(query, k=2)

    if not context:
        return "No relevant information was found in the documents."

    return context