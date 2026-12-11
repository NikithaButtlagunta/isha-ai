from document_loader import load_all_documents


documents = load_all_documents()


print(
    f"Loaded {len(documents)} document(s).\n"
)


for document in documents:

    print(
        "===================================="
    )

    print(
        f"Source: {document['source']}"
    )

    print(
        "===================================="
    )

    print(
        document["text"][:1000]
    )

    print()