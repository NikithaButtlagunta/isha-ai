import pytest
from chatbot.document_loader import load_document


def test_load_text_document(tmp_path):
    document_path = tmp_path / "sample.txt"
    expected_text = "Python is useful for building AI applications."

    document_path.write_text(expected_text, encoding="utf-8")

    result = load_document(document_path)

    assert result == expected_text


def test_unsupported_document_type(tmp_path):
    document_path = tmp_path / "sample.xyz"
    document_path.write_text("Sample content", encoding="utf-8")

    with pytest.raises(ValueError):
        load_document(document_path)
