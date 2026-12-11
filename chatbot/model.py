from langchain_ollama import ChatOllama

from .tools import (
    calculator,
    get_current_time,
    search_documents,
)


OLLAMA_BASE_URL = "http://localhost:11434"
MODEL_NAME = "llama3.2"


def get_model():
    """
    Ollama model with tool-calling enabled.
    """

    model = ChatOllama(
        model=MODEL_NAME,
        base_url=OLLAMA_BASE_URL,
        temperature=0.2,
        timeout=120,
    )

    return model.bind_tools([
        calculator,
        get_current_time,
        search_documents,
    ])


def get_plain_model():
    """
    Plain Ollama model without tools.
    """

    return ChatOllama(
        model=MODEL_NAME,
        base_url=OLLAMA_BASE_URL,
        temperature=0.2,
        timeout=120,
    )
