
import uuid

import pytest
from fastapi.testclient import TestClient

import backend.main as main
from chatbot.memory import Memory


@pytest.fixture
def api_client(tmp_path, monkeypatch):
    """
    Use an isolated SQLite database and a mocked AI agent.
    """

    database_path = tmp_path / "integration_memory.db"

    def temporary_memory():
        return Memory(db_path=str(database_path))

    # Replace production memory with temporary test memory.
    monkeypatch.setattr(main, "Memory", temporary_memory)

    # Avoid calling Ollama during integration tests.
    monkeypatch.setattr(
        main,
        "run_agent",
        lambda **kwargs: "Integration test response.",
    )

    session_id = f"test-session-{uuid.uuid4()}"

    client = TestClient(main.app)

    yield {
        "client": client,
        "database_path": database_path,
        "session_id": session_id,
    }

    client.close()

    # Clean up the test session.
    main.sessions.pop(session_id, None)
    main.session_locks.pop(session_id, None)
    main.pending_forget_actions.pop(session_id, None)


# =========================================================
# TEST 1: HEALTH ENDPOINT
# =========================================================

def test_health_endpoint(api_client):

    response = api_client["client"].get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"


# =========================================================
# TEST 2: CHAT SAVES AND RETRIEVES MEMORY
# =========================================================

def test_chat_saves_memory_and_memory_endpoint_returns_it(api_client):

    response = api_client["client"].post(
        "/chat",
        json={
            "message": "I know Python.",
            "session_id": api_client["session_id"],
        },
    )

    assert response.status_code == 200

    assert (
        response.json()["response"]
        == "Integration test response."
    )

    # Retrieve saved memories through the API.
    memories_response = api_client["client"].get("/memory")

    assert memories_response.status_code == 200

    memories = memories_response.json()["memories"]

    assert any(
        "Python" in item["content"]
        and item["category"] == "skills"
        for item in memories
    )


# =========================================================
# TEST 3: MEMORY SUMMARY
# =========================================================

def test_memory_summary_counts_match_memory_endpoints(api_client):

    response = api_client["client"].post(
        "/chat",
        json={
            "message": "I am learning machine learning.",
            "session_id": api_client["session_id"],
        },
    )

    assert response.status_code == 200

    memories_response = api_client["client"].get("/memory")

    summary_response = api_client["client"].get(
        "/memory/summary"
    )

    assert memories_response.status_code == 200
    assert summary_response.status_code == 200

    memories = memories_response.json()["memories"]
    summary = summary_response.json()

    assert summary["active_memories"] == len(memories)

    assert summary["total_memories"] == len(memories)

    assert summary["total_all_memories"] == (
        summary["active_memories"]
        + summary["archived_memories"]
    )


# =========================================================
# TEST 4: RETIRE ONE EMPLOYER WITHOUT AFFECTING ANOTHER
# =========================================================

def test_chat_retirement_archives_only_the_named_employer(api_client):

    # Create two active employer memories in the test database.
    seed_memory = Memory(
        db_path=str(api_client["database_path"])
    )

    try:
        seed_memory.save_memory(
            "I work at Sparc Technology Services.",
            category="work",
            role="user",
        )

        seed_memory.save_memory(
            "I work at Amazon.",
            category="work",
            role="user",
        )

    finally:
        seed_memory.close()

    # Ask Isha AI to retire only Sparc.
    response = api_client["client"].post(
        "/chat",
        json={
            "message": (
                "I no longer work at Sparc Technology Services."
            ),
            "session_id": api_client["session_id"],
        },
    )

    assert response.status_code == 200

    # Retrieve active and archived memories.
    active_response = api_client["client"].get("/memory")

    archived_response = api_client["client"].get(
        "/memory/archived"
    )

    assert active_response.status_code == 200
    assert archived_response.status_code == 200

    active_memories = active_response.json()["memories"]

    archived_memories = archived_response.json()["memories"]

    active_work = [
        item["content"]
        for item in active_memories
        if item["category"] == "work"
    ]

    archived_work = [
        item["content"]
        for item in archived_memories
        if item["category"] == "work"
    ]

    # Amazon must remain active.
    assert any(
        "Amazon" in item
        for item in active_work
    )

    # Sparc must no longer be active.
    assert not any(
        "Sparc" in item
        for item in active_work
    )

    # Sparc must be archived.
    assert any(
        "Sparc" in item
        for item in archived_work
    )

    # Amazon must not be archived.
    assert not any(
        "Amazon" in item
        for item in archived_work
    )
