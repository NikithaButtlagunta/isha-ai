import pytest

from chatbot.memory import Memory


@pytest.fixture
def memory(tmp_path):
    """Use an isolated SQLite database for every test."""
    instance = Memory(db_path=str(tmp_path / "test_memory.db"))
    yield instance
    instance.close()


def test_switching_from_java_to_python_archives_only_java(memory):
    memory.save_memory("I know Java.", category="skills")
    memory.save_memory("I know SQL.", category="skills")

    memory.save_memory(
        "I switched from Java to Python.",
        category="skills",
    )

    active = memory.get_memories_by_category("skills")
    historical = memory.get_historical_memories(category="skills")

    active_content = [row["content"] for row in active]
    historical_content = [row["content"] for row in historical]

    assert "I know Java." not in active_content
    assert "I know SQL." in active_content
    assert "I switched from Java to Python." in active_content
    assert "I know Java." in historical_content


def test_replacing_java_with_python_archives_only_java(memory):
    memory.save_memory("I know Java.", category="skills")
    memory.save_memory("I know SQL.", category="skills")

    memory.save_memory(
        "I replaced Java with Python.",
        category="skills",
    )

    active_content = [
        row["content"]
        for row in memory.get_memories_by_category("skills")
    ]
    historical_content = [
        row["content"]
        for row in memory.get_historical_memories(category="skills")
    ]

    assert "I know Java." not in active_content
    assert "I know SQL." in active_content
    assert "I replaced Java with Python." in active_content
    assert "I know Java." in historical_content


def test_unrelated_skill_remains_active_after_skill_transition(memory):
    memory.save_memory("I know Java.", category="skills")
    memory.save_memory("I know SQL.", category="skills")
    memory.save_memory("I know C++.", category="skills")

    memory.save_memory(
        "I switched from Java to Python.",
        category="skills",
    )

    active_content = [
        row["content"]
        for row in memory.get_memories_by_category("skills")
    ]

    assert "I know SQL." in active_content
    assert "I know C++." in active_content
