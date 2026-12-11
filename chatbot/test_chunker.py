from document_loader import load_documents
from chunker import split_documents


documents = load_documents("documents")

chunks = split_documents(documents)

print(f"Total chunks: {len(chunks)}")
print()

for chunk in chunks:
    print(f"Chunk ID: {chunk['chunk_id']}")
    print(f"Source: {chunk['source']}")
    print(chunk["content"])
    print("-" * 60)