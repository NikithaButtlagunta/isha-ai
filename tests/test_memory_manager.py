from chatbot.memory_manager import MemoryManager


def test_memory_categories():
    manager = MemoryManager()

    examples = {
        "My name is Nikki.": "identity",
        "I currently work as a Data Analyst.": "work",
        "I completed my master's degree.": "education",
        "I know Python.": "skills",
        "I built an AI chatbot.": "projects",
        "I want to become an AI engineer.": "goals",
        "I prefer Python for AI development.": "preferences",
        "I am learning machine learning.": "learning",
    }

    for statement, expected_category in examples.items():
        assert manager.get_memory_category(statement) == expected_category


def test_confirmed_statement_is_saved():
    manager = MemoryManager()

    result = manager.classify_statement("I know Python.")

    assert result["action"] == "save"
    assert result["category"] == "skills"
    assert result["confidence"] == "high"


def test_uncertain_statement_is_not_saved():
    manager = MemoryManager()

    result = manager.classify_statement(
        "I might learn Rust in the future."
    )

    assert result["action"] == "skip"
    assert result["confidence"] == "low"


def test_forgetting_request():
    manager = MemoryManager()

    result = manager.classify_statement(
        "Please forget that I know Java."
    )

    assert result["action"] == "forget"
    assert "java" in result["keywords"]


def test_historical_statement():
    manager = MemoryManager()

    result = manager.classify_statement(
        "I previously worked as a Software Engineer."
    )

    assert result["action"] == "historical"
    assert result["category"] == "work"


def test_skill_transition():
    manager = MemoryManager()

    result = manager.classify_statement(
        "I switched from Java to Python."
    )

    assert result["action"] == "correction"
    assert result["category"] == "skills"
    assert result["transition"]["old_skill"] == "java"
    assert result["transition"]["new_skill"] == "python"


def test_question_is_not_saved():
    manager = MemoryManager()

    result = manager.classify_statement(
        "Do I know Python?"
    )

    assert result["action"] == "skip"
    assert result["confidence"] == "none"


def test_split_multiple_statements():
    manager = MemoryManager()

    statements = manager.split_statements(
        "I know Python. I am learning SQL!"
    )

    assert len(statements) == 2
    assert statements[0] == "I know Python"
    assert statements[1] == "I am learning SQL"
