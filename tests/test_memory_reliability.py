
import pytest

from chatbot.memory import Memory


@pytest.fixture
def memory(tmp_path):
    """Use an isolated SQLite database for every test."""
    instance = Memory(db_path=str(tmp_path / "reliability_test.db"))
    yield instance
    instance.close()


def test_multiple_employers_remain_active(memory):
    memory.save_memory(
        "I work at Sparc Technology Services.",
        category="work",
    )

    memory.save_memory(
        "I work at Amazon.",
        category="work",
    )

    active = memory.get_memories_by_category("work")
    active_content = [row["content"] for row in active]

    assert "I work at Sparc Technology Services." in active_content
    assert "I work at Amazon." in active_content


def test_historical_job_does_not_replace_current_job(memory):
    memory.save_memory(
        "I currently work as a Data Analyst.",
        category="work",
    )

    memory.save_memory(
        "I previously worked as a Software Engineer.",
        category="work",
    )

    active = memory.get_memories_by_category("work")
    historical = memory.get_historical_memories(category="work")

    active_content = [row["content"] for row in active]
    historical_content = [row["content"] for row in historical]

    assert "I currently work as a Data Analyst." in active_content
    assert "I previously worked as a Software Engineer." not in active_content
    assert "I previously worked as a Software Engineer." in historical_content


def test_saving_same_memory_twice_does_not_create_duplicates(memory):
    statement = "I know Python."

    memory.save_memory(statement, category="skills")
    memory.save_memory(statement, category="skills")

    active = memory.get_memories_by_category("skills")

    matching = [
        row for row in active
        if row["content"] == statement
    ]

    assert len(matching) == 1


def test_user_and_assistant_memories_are_isolated(memory):
    memory.save_memory(
        "I currently work as a Data Analyst.",
        category="work",
        role="user",
    )

    memory.save_memory(
        "I currently work as a Software Engineer.",
        category="work",
        role="assistant",
    )

    user_memories = memory.get_memories_by_category(
        "work",
        role="user",
    )

    assistant_memories = memory.get_memories_by_category(
        "work",
        role="assistant",
    )

    assert len(user_memories) == 1
    assert len(assistant_memories) == 1

    assert user_memories[0]["content"] == (
        "I currently work as a Data Analyst."
    )

    assert assistant_memories[0]["content"] == (
        "I currently work as a Software Engineer."
    )
