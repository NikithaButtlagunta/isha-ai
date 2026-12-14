import pytest
from chatbot.memory import Memory


@pytest.fixture
def memory(tmp_path):
    database_path = tmp_path / "test_memory.db"
    instance = Memory(db_path=str(database_path))
    yield instance
    instance.close()


def test_save_memory(memory):
    result = memory.save_memory(
        content="I enjoy programming in Python.",
        category="skills",
        role="user",
    )
    assert result is not None
    assert memory.count_memories(role="user") >= 1


def test_search_memory(memory):
    memory.save_memory(
        content="I enjoy programming in Python.",
        category="skills",
        role="user",
    )
    results = memory.search_memory("Python")
    assert len(results) > 0
    assert any("Python" in result[1] for result in results)


def test_memory_category(memory):
    memory.save_memory(
        content="I am learning machine learning.",
        category="learning",
        role="user",
    )
    results = memory.get_memories_by_category("learning")
    assert len(results) > 0
    assert any(
        "machine learning" in result["content"].lower()
        for result in results
    )
