
# Isha AI — Personal AI Assistant

Isha AI is a locally running personal AI assistant built with Python, FastAPI, React, and Ollama. It combines conversational AI, persistent memory, and document retrieval in one application.

The project explores how locally hosted language models can work with long-term memory, conversation history, and retrieval-augmented generation (RAG).

## Features

- **AI Conversation:** Chat with a locally hosted Llama 3.2 model through Ollama.
- **Long-Term Memory:** Store and retrieve user information using SQLite.
- **Memory Management:** Support memory updates, corrections, historical information, and forgetting.
- **Document Search:** Retrieve relevant information from indexed documents using semantic search.
- **Document Processing:** Load PDF, DOCX, and TXT documents.
- **AI Tools:** Use calculator, current-time, and document-search tools.
- **Web Interface:** Interact with the assistant through a React frontend.
- **Local Processing:** Run the language model and application locally without requiring a hosted LLM API.

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, JavaScript, CSS, Vite |
| Backend | Python, FastAPI |
| Language Model | Ollama, Llama 3.2 |
| AI Framework | LangChain |
| Vector Database | ChromaDB |
| Embeddings | Hugging Face Sentence Transformers |
| Persistent Memory | SQLite |
| Document Processing | PyPDF, python-docx |
| Testing | Pytest |

## Project Structure

```text
isha-ai/
├── backend/
│   └── main.py
├── chatbot/
│   ├── agent.py
│   ├── app.py
│   ├── chunker.py
│   ├── document_loader.py
│   ├── embeddings.py
│   ├── history.py
│   ├── memory.py
│   ├── memory_manager.py
│   ├── model.py
│   ├── tools.py
│   └── vector_store.py
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── README.md
├── tests/
├── .gitignore
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

Local databases, uploaded documents, vector indexes, virtual environments, and other runtime data are maintained separately and excluded from version control.

## Prerequisites

Install the following before running the project:

- Python 3.14.6
- Node.js and npm
- Ollama
- Git

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/NikithaButtlagunta/isha-ai.git
cd isha-ai
```

### 2. Create and activate a Python virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install Python dependencies

For application use:

```bash
python -m pip install -r requirements.txt
```

For development and testing:

```bash
python -m pip install -r requirements-dev.txt
```

### 4. Install and configure Ollama

Install Ollama from:

https://ollama.com/

Download the Llama 3.2 model:

```bash
ollama pull llama3.2
```

Verify that the model is available:

```bash
ollama list
```

Keep Ollama running while using Isha AI.

### 5. Start the backend

From the project root, with the virtual environment activated:

```bash
uvicorn backend.main:app --reload --port 8000
```

Backend address:

http://localhost:8000

Health check:

http://localhost:8000/health

### 6. Start the frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the local frontend address displayed by Vite, normally:

http://localhost:5173

## Running Tests

The project uses Pytest for unit tests, memory reliability tests, and API integration tests.

Run the complete test suite from the project root:

```bash
pytest -v
```

Check installed dependency consistency:

```bash
python -m pip check
```

The current development test suite contains 34 passing tests.

## How It Works

1. The React frontend sends user messages to the FastAPI backend.
2. The backend processes requests through the chatbot agent.
3. Ollama provides responses using the locally hosted Llama 3.2 model.
4. SQLite stores persistent user memories and conversation-related information.
5. ChromaDB stores document embeddings for semantic retrieval.
6. LangChain connects the model, tools, document retrieval, and conversation workflows.

## Local Data and Privacy

Isha AI is designed for local execution.

The language model runs through Ollama on the user's machine. Application memory is stored in SQLite, and document embeddings are maintained in a local ChromaDB index.

Users should keep private documents, database files, credentials, and local environment files out of public version control.

## Future Improvements

- Improve conversational memory retrieval and reasoning.
- Expand the available AI tools.
- Enhance document understanding and retrieval.
- Improve automated testing and application monitoring.
- Add further AI-powered personal productivity features.

## Project Status

Isha AI is an actively developed personal AI assistant. Its core conversational, memory, document retrieval, and tool workflows have been implemented and tested.

## Author

**Nikitha Buttlagunta**

GitHub: https://github.com/NikithaButtlagunta
