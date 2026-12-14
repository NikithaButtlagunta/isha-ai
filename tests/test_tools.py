
from types import SimpleNamespace

from chatbot import tools


# =========================================================
# CALCULATOR TESTS
# =========================================================

def test_calculator_valid_expression():
    result = tools.calculator.invoke({
        "expression": "245 * 18 + 350"
    })

    assert result == "4760"


def test_calculator_rejects_invalid_expression():
    result = tools.calculator.invoke({
        "expression": "import os"
    })

    assert "Invalid mathematical expression" in result


# =========================================================
# DATE AND TIME TEST
# =========================================================

def test_current_time_returns_formatted_value():
    result = tools.get_current_time.invoke({})

    assert isinstance(result, str)
    assert " at " in result
    assert len(result) > 15


# =========================================================
# DOCUMENT HELPER TESTS
# =========================================================

def test_document_content_and_metadata():
    document = SimpleNamespace(
        page_content="Python supports AI development.",
        metadata={"category": "skills"},
    )

    result = {"document": document}

    assert (
        tools.get_document_content(result)
        == "Python supports AI development."
    )

    assert tools.get_document_metadata(result) == {
        "category": "skills"
    }


def test_duplicate_chunks_are_removed():
    results = [
        {
            "source": "resume.pdf",
            "chunk_id": "chunk-1",
            "document": SimpleNamespace(
                page_content="Python developer experience."
            ),
        },
        {
            "source": "resume.pdf",
            "chunk_id": "chunk-1",
            "document": SimpleNamespace(
                page_content="Python developer experience."
            ),
        },
        {
            "source": "resume.pdf",
            "chunk_id": "chunk-2",
            "document": SimpleNamespace(
                page_content="SQL and database experience."
            ),
        },
    ]

    unique_results = tools.remove_duplicate_chunks(results)

    assert len(unique_results) == 2


# =========================================================
# INTERNSHIP COMPANY DETECTION TEST
# =========================================================

def test_detect_requested_companies():
    result = tools.detect_requested_companies(
        "Compare my internship experience at Plasmid and Cantilever Labs."
    )

    assert result == [
        "Cantilever Labs",
        "Plasmid",
    ]


# =========================================================
# MEMORY SEARCH TEST
# =========================================================

def test_search_memory_returns_actual_memory_content(monkeypatch):

    class FakeMemory:

        def get_memories_by_category(
            self,
            category,
            role="user",
        ):
            return [
                {
                    "role": "user",
                    "content": "I use Python.",
                    "category": "skills",
                }
            ]

        def search_memory(self, query):
            return [
                ("user", "I use Python.", 0.95, "skills")
            ]

        def close(self):
            pass

    monkeypatch.setattr(
        tools,
        "Memory",
        FakeMemory,
    )

    result = tools.search_memory.invoke({
        "query": "Python",
        "category": "",
    })

    assert "[skills]" in result
    assert "I use Python." in result


# =========================================================
# MEMORY TUPLE FORMATTING TEST
# =========================================================

def test_search_memory_formats_tuple_correctly(monkeypatch):

    class FakeMemory:

        def get_memories_by_category(
            self,
            category,
            role="user",
        ):
            return []

        def search_memory(self, query):
            return [
                ("user", "I know Python.", 0.95, "skills")
            ]

        def close(self):
            pass

    monkeypatch.setattr(
        tools,
        "Memory",
        FakeMemory,
    )

    # This query intentionally avoids automatic
    # category detection so the tuple search path runs.

    result = tools.search_memory.invoke({
        "query": "Tell me something about myself",
        "category": "",
    })

    assert "[skills]" in result
    assert "I know Python." in result
    assert "0.95" not in result
