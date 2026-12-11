# Isha AI — Personal AI Assistant

Isha AI is a locally running personal AI assistant designed to provide conversational assistance, long-term memory, document search, and intelligent information retrieval.

The application combines a Python-based backend, a React frontend, local language models, and persistent storage to create a personal AI workspace.

## Features

- **AI Conversation:** Interact with a locally hosted language model.
- **Long-Term Memory:** Store, retrieve, update, and manage personal information using SQLite.
- **Memory Management:** Support memory categories, corrections, historical records, and forgetting requests.
- **Retrieval-Augmented Generation (RAG):** Search personal documents using semantic retrieval.
- **Document Processing:** Load and process TXT, PDF, and DOCX files.
- **AI Tools:** Calculator, current-time retrieval, and document-search functionality.
- **Local AI Processing:** Use Ollama to run language models locally.
- **Modern Web Interface:** React-based interface for interacting with Isha AI.

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, JavaScript, CSS, Vite |
| Backend | Python, FastAPI |
| Language Model | Ollama, Llama 3.2 |
| AI Framework | LangChain |
| Vector Database | ChromaDB |
| Embeddings | Hugging Face Sentence Transformers |
| Long-Term Memory | SQLite |
| Document Processing | PyPDF, python-docx |

## Project Structure

```text
ai-learning-phase/
│
├── backend/
│   ├── main.py
│   └── __init__.py
│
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
│   ├── rag.py
│   ├── tools.py
│   └── vector_store.py
│
├── frontend/
│   ├── public/
│   ├── src/
│   ├── package.json
│   └── vite.config.js
│
├── requirements.txt
├── README.md
└── .gitignore
```

Local databases, private documents, model data, and virtual environments are excluded from version control.

## Prerequisites

Install the following before running the application:

- Python 3.11 or later (a compatible Python environment is required).
- Node.js and npm.
- Ollama.
- Git.

## Installation and Setup

### 1. Clone the repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
cd ai-learning-phase
```

Replace `YOUR_GITHUB_REPOSITORY_URL` with the actual repository URL.

### 2. Create and activate a Python environment

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install Python dependencies

```powershell
pip install -r requirements.txt
```

### 4. Install and configure Ollama

Install Ollama from:

https://ollama.com/

Download the language model:

```bash
ollama pull llama3.2
```

Make sure Ollama is running locally.

### 5. Start the backend

From the project root:

```bash
uvicorn backend.main:app --reload --port 8000
```

Backend address:

http://localhost:8000

API documentation:

http://localhost:8000/docs

### 6. Start the frontend

Open another terminal:

```powershell
cd frontend
npm install
npm run dev
```

Frontend address:

http://localhost:5173

## How It Works

1. The React frontend sends user messages to the FastAPI backend.
2. The backend processes requests through the AI agent.
3. Ollama provides local language-model inference.
4. SQLite stores persistent conversational memories.
5. ChromaDB supports document indexing and semantic retrieval.
6. LangChain integrates the language model, tools, and retrieval workflow.
7. The backend returns responses to the frontend.

## Privacy and Data Storage

Isha AI is designed around local processing and locally stored information.

- Ollama runs the language model locally.
- SQLite stores application memories.
- ChromaDB stores document embeddings.
- Personal documents are maintained locally.
- Sensitive databases and local configuration files are excluded from Git.

Local processing does not automatically guarantee complete privacy; external integrations and application configuration should also be reviewed.

## Future Improvements

- Enhanced conversational intelligence.
- Improved memory retrieval and contextual understanding.
- Additional AI tools and automation.
- More advanced document understanding.
- Improved user experience and interface features.
- Expanded AI and machine-learning capabilities.

## Project Status

Isha AI is an actively developed personal AI assistant. Its backend, frontend, memory management, document retrieval, and local model integration are being developed incrementally.

## Author

**Nikitha Buttlagunta**

Personal AI Assistant Project — Isha AI