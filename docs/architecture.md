![Isha AI System Architecture](image-1.png)

What my code actually implements
1. React → FastAPI: The frontend sends messages to the /chat endpoint.
2. FastAPI → Chatbot Agent: The backend manages sessions, conversation history, and request processing.
3. Memory: SQLite is accessed through the Memory class. The agent retrieves memories directly; memory statements are also processed by the application.
4. RAG: Documents are loaded, split into chunks, embedded using Hugging Face Sentence Transformers, and stored in ChromaDB.
5. LLM: Ollama runs Llama 3.2 and generates responses.
6. Tools: The model supports calculator, current-time, and document-search tools.