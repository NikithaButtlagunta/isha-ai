import pytest

from chatbot.memory import Memory


@pytest.fixture
def memory(tmp_path):
    """Create an isolated SQLite database for this regression test."""
    instance = Memory(db_path=str(tmp_path / "work_retirement_test.db"))
    yield instance
    instance.close()


def test_retiring_sparc_does_not_archive_amazon(memory):
    memory.save_memory(
        "I work at Sparc Technology Services.",
        category="work",
    )
    memory.save_memory(
        "I work at Amazon.",
        category="work",
    )

    # Both employers must remain active as separate work facts.
    active_before_retirement = [
        row["content"]
        for row in memory.get_memories_by_category("work")
    ]
    assert "I work at Sparc Technology Services." in active_before_retirement
    assert "I work at Amazon." in active_before_retirement

    # Use the exact subject tokens for Sparc, not broad terms such as
    # "work" or "company", which could match unrelated employers.
    archived_ids = memory.retire_memory(
        keywords=["sparc", "technology", "services"],
        category="work",
        role="user",
    )

    active_work = memory.get_memories_by_category("work")
    historical_work = memory.get_historical_memories(category="work")

    active_content = [row["content"] for row in active_work]
    historical_content = [row["content"] for row in historical_work]

    assert archived_ids
    assert "I work at Amazon." in active_content
    assert "I work at Sparc Technology Services." not in active_content
    assert "I work at Sparc Technology Services." in historical_content
    assert "I work at Amazon." not in historical_content
