from langchain_core.documents import Document
from chatbot.chunker import split_documents


def test_split_documents():
    text = (
        "Python is a programming language. "
        "It is useful for AI and machine learning. "
    ) * 100

    document = Document(
        page_content=text,
        metadata={"source": "test_document.txt"},
    )

    chunks = split_documents([document])

    assert len(chunks) > 1
    assert all(isinstance(chunk, Document) for chunk in chunks)
    assert all(chunk.page_content.strip() for chunk in chunks)
    assert all(
        chunk.metadata["source"] == "test_document.txt"
        for chunk in chunks
    )
