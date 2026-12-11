import { useEffect, useState } from "react";
import "./App.css";

const API_URL = "http://localhost:8000";

const suggestions = [
  {
    icon: "✦",
    title: "Explain something",
    prompt: "Explain how retrieval augmented generation works.",
  },
  {
    icon: "⌘",
    title: "Help me code",
    prompt: "Help me understand how Python decorators work.",
  },
  {
    icon: "◈",
    title: "Explore AI",
    prompt: "What are the latest important concepts in AI engineering?",
  },
];

const categoryIcons = {
  identity: "◎",
  work: "▣",
  education: "⌂",
  skills: "✳",
  projects: "▤",
  goals: "◉",
  preferences: "◇",
  learning: "⌘",
};

function createSessionId() {
  return window.crypto && window.crypto.randomUUID
    ? window.crypto.randomUUID()
    : `session-${Date.now()}`;
}

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [activeView, setActiveView] = useState("chat");
  const [memoryOpen, setMemoryOpen] = useState(true);
  const [sessionId, setSessionId] = useState(createSessionId);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  const [systemStatus, setSystemStatus] = useState({
    backend: "checking",
    ollama: "checking",
    model: "llama3.2",
  });

  const [memoryData, setMemoryData] = useState({
    total: 0,
    memories: [],
  });

  const [archivedMemoryData, setArchivedMemoryData] = useState({
    total: 0,
    memories: [],
  });

  const [memoryTab, setMemoryTab] = useState("active");

  const [memorySummary, setMemorySummary] = useState({
    total_memories: 0,
    active_memories: 0,
    archived_memories: 0,
    total_all_memories: 0,
    categories: {},
    archived_categories: {},
  });

  const [knowledgeData, setKnowledgeData] = useState({
    status: "checking",
    total_chunks: 0,
    total_sources: 0,
    sources: [],
  });

  // Load dashboard information from the existing FastAPI endpoints.
  const loadDashboard = async () => {
    try {
      const [
        statusResponse,
        memoryResponse,
        archivedMemoryResponse,
        summaryResponse,
        knowledgeResponse,
      ] = await Promise.all([
        fetch(`${API_URL}/status`),
        fetch(`${API_URL}/memory`),
        fetch(`${API_URL}/memory/archived`),
        fetch(`${API_URL}/memory/summary`),
        fetch(`${API_URL}/knowledge`),
      ]);

      if (statusResponse.ok) {
        setSystemStatus(await statusResponse.json());
      } else {
        setSystemStatus((previous) => ({
          ...previous,
          backend: "offline",
          ollama: "offline",
        }));
      }

      if (memoryResponse.ok) {
        setMemoryData(await memoryResponse.json());
      }

      if (archivedMemoryResponse.ok) {
        setArchivedMemoryData(await archivedMemoryResponse.json());
      }

      if (summaryResponse.ok) {
        setMemorySummary(await summaryResponse.json());
      }

      if (knowledgeResponse.ok) {
        setKnowledgeData(await knowledgeResponse.json());
      }
    } catch (err) {
      console.error("Dashboard loading error:", err);
      setSystemStatus((previous) => ({
        ...previous,
        backend: "offline",
        ollama: "offline",
      }));
    }
  };

  useEffect(() => {
    loadDashboard();

    const interval = setInterval(loadDashboard, 30000);
    return () => clearInterval(interval);
  }, []);

  // Send a message to the existing FastAPI chat endpoint.
  const sendMessage = async (messageText = input) => {
    const text = messageText.trim();

    if (!text || isLoading) return;

    setError("");
    setInput("");
    setActiveView("chat");

    setMessages((previous) => [
      ...previous,
      { role: "user", content: text },
    ]);

    setIsLoading(true);

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          message: text,
          session_id: sessionId,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to generate a response.");
      }

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content: data.response,
        },
      ]);

      if (data.session_id) {
        setSessionId(data.session_id);
      }

      // Refresh memory, knowledge base, and service status after a response.
      loadDashboard();
    } catch (err) {
      setError(
        err.message === "Failed to fetch"
          ? "Cannot connect to Isha AI. Please check whether the backend is running."
          : err.message
      );
    } finally {
      setIsLoading(false);
    }
  };

  // Start a fresh conversation without clearing saved memory.
  const startNewChat = () => {
    setMessages([]);
    setInput("");
    setError("");
    setSessionId(createSessionId());
    setActiveView("chat");
  };

  const formatCategory = (category) =>
    category.charAt(0).toUpperCase() + category.slice(1);

  return (
    <div className="app-shell">
      {/* SIDEBAR */}
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">
            <img src="/isha-ai-logo.png" alt="Isha AI logo" />
          </div>

          <div>
            <h2>
              Isha<span>.AI</span>
            </h2>
            <p>PERSONAL AI SPACE</p>
          </div>
        </div>

        <button className="new-chat" onClick={startNewChat}>
          <span>＋</span> New conversation
        </button>

        <div className="side-label">WORKSPACE</div>

        <button
          className={`nav-item ${activeView === "chat" ? "selected" : ""}`}
          onClick={() => setActiveView("chat")}
        >
          <span>✦</span> AI Assistant
        </button>

        <button
          className={`nav-item ${activeView === "memory" ? "selected" : ""}`}
          onClick={() => setActiveView("memory")}
        >
          <span>◈</span> Memory space
        </button>

        <button
          className={`nav-item ${activeView === "knowledge" ? "selected" : ""}`}
          onClick={() => setActiveView("knowledge")}
        >
          <span>⌘</span> Knowledge base
        </button>

        <div className="side-label recent-label">
          CURRENT CONVERSATION
        </div>

        <div className="recent-item">
          <span>◌</span>
          {messages.length > 0
            ? messages.find((message) => message.role === "user")
                ?.content.slice(0, 24) || "New conversation"
            : "New conversation"}
        </div>

        <div className="sidebar-bottom">
          <div className="profile">
            <div className="avatar">N</div>

            <div className="profile-info">
              <strong>Nikki</strong>
              <span>Personal workspace</span>
            </div>

            <span className="profile-menu">•••</span>
          </div>

          <div className="local-status">
            <span className="status-dot" />
            Local AI environment
          </div>
        </div>
      </aside>

      {/* MAIN AREA */}
      <main className="main-area">
        <header className="topbar">
          <div className="breadcrumb">
            Workspace <span>/</span>{" "}
            {activeView === "chat"
              ? "AI Assistant"
              : activeView === "memory"
                ? "Memory Space"
                : "Knowledge Base"}
          </div>

          <div className="top-actions">
            <span className="model-chip">
              <span
                className="status-dot"
                style={{
                  background:
                    systemStatus.ollama === "online" ? "#49d6a0" : "#e3ac61",
                }}
              />
              LLAMA 3.2
            </span>

            <button
              className="icon-button"
              title="Memory panel"
              onClick={() => setMemoryOpen(!memoryOpen)}
            >
              ◫
            </button>
          </div>
        </header>

        <div className="workspace">
          {/* CHAT VIEW */}
          <section className="chat-column">
            {activeView === "chat" ? (
              <>
                {messages.length === 0 ? (
                  <div className="welcome-area">
                    <div className="orb-wrap">
                      <div className="orb-ring ring-one" />
                      <div className="orb-ring ring-two" />

                      <div className="ai-orb">
                        <img src="/isha-ai-logo.png" alt="Isha AI logo" />
                      </div>
                    </div>

                    <div className="eyebrow">
                      YOUR PERSONAL INTELLIGENCE
                    </div>

                    <h1>
                      Think beyond.
                      <br />
                      <span>Explore anything.</span>
                    </h1>

                    <p>
                      Your AI companion, powered locally.
                      <br />
                      A space for ideas, knowledge, and discovery.
                    </p>
                  </div>
                ) : (
                  <div className="messages">
                    {messages.map((message, index) => (
                      <div
                        className={`message-row ${message.role}`}
                        key={index}
                      >
                        <div className="message-avatar">
                          {message.role === "user" ? (
                            "N"
                          ) : (
                            <img src="/isha-ai-logo.png" alt="Isha AI" />
                          )}
                        </div>

                        <div className="message-content">
                          <span className="message-author">
                            {message.role === "user" ? "YOU" : "Isha AI"}
                          </span>
                          <p>{message.content}</p>
                        </div>
                      </div>
                    ))}

                    {isLoading && (
                      <div className="message-row assistant">
                        <div className="message-avatar">
                          <img src="/isha-ai-logo.png" alt="Isha AI" />
                        </div>

                        <div className="message-content">
                          <span className="message-author">ISHA AI</span>
                          <p className="loading-message">
                            Isha is thinking
                            <span className="typing-dots">...</span>
                          </p>
                        </div>
                      </div>
                    )}
                  </div>
                )}

                {error && (
                  <div className="error-message">
                    <span>⚠</span> {error}
                  </div>
                )}

                {messages.length === 0 && (
                  <div className="suggestions">
                    <div className="suggestion-heading">
                      WHERE SHOULD WE START?
                    </div>

                    <div className="suggestion-grid">
                      {suggestions.map((item) => (
                        <button
                          className="suggestion-card"
                          key={item.title}
                          onClick={() => setInput(item.prompt)}
                        >
                          <span className="suggestion-icon">{item.icon}</span>
                          <strong>{item.title}</strong>
                          <span>{item.prompt}</span>
                          <span className="card-arrow">↗</span>
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {/* MESSAGE COMPOSER */}
                <div className="composer">
                  <textarea
                    value={input}
                    onChange={(event) => setInput(event.target.value)}
                    onKeyDown={(event) => {
                      if (event.key === "Enter" && !event.shiftKey) {
                        event.preventDefault();
                        sendMessage();
                      }
                    }}
                    placeholder="Ask anything. Your thoughts start here..."
                    rows="2"
                    disabled={isLoading}
                  />

                  <div className="composer-footer">
                    <span>
                      <span className="composer-dot" />
                      Private · Local AI workspace
                    </span>

                    <button
                      className="send-button"
                      onClick={() => sendMessage()}
                      disabled={!input.trim() || isLoading}
                      title="Send message"
                    >
                      {isLoading ? "…" : "↑"}
                    </button>
                  </div>
                </div>

                <div className="disclaimer">
                  AI can make mistakes. Verify important information.
                </div>
              </>
            ) : activeView === "memory" ? (
              /* MEMORY VIEW */
              <div className="secondary-view">
                <div className="eyebrow">PERSONAL CONTEXT</div>
                <h1>Memory space</h1>
                <p>
                  Information your assistant remembers across conversations.
                </p>

                <div className="memory-dashboard">
                  <div className="knowledge-stats memory-counts">
                    <div className="dashboard-stat">
                      <span>Active memories</span>
                      <strong>
                        {memorySummary.active_memories ??
                          memorySummary.total_memories}
                      </strong>
                    </div>

                    <div className="dashboard-stat">
                      <span>Archived memories</span>
                      <strong>
                        {memorySummary.archived_memories ??
                          archivedMemoryData.total}
                      </strong>
                    </div>

                    <div className="dashboard-stat">
                      <span>Total memories</span>
                      <strong>
                        {memorySummary.total_all_memories ??
                          ((memorySummary.total_memories ?? memoryData.total) +
                            (archivedMemoryData.total ?? 0))}
                      </strong>
                    </div>
                  </div>

                  <div className="memory-tabs">
                    <button
                      type="button"
                      className={
                        memoryTab === "active"
                          ? "memory-tab active"
                          : "memory-tab"
                      }
                      onClick={() => setMemoryTab("active")}
                    >
                      Active ({memoryData.total})
                    </button>

                    <button
                      type="button"
                      className={
                        memoryTab === "archived"
                          ? "memory-tab active"
                          : "memory-tab"
                      }
                      onClick={() => setMemoryTab("archived")}
                    >
                      Archived ({archivedMemoryData.total})
                    </button>
                  </div>

                  {memoryTab === "active" && (
                    <>
                      <h3>Saved memories</h3>

                      {memoryData.memories.length === 0 ? (
                        <div className="placeholder-panel">
                          <div className="placeholder-icon">◇</div>
                          <strong>No active memories found</strong>
                          <span>
                            Tell Isha something useful to remember.
                          </span>
                        </div>
                      ) : (
                        memoryData.memories.map((memory) => (
                          <div className="saved-memory" key={memory.id}>
                            <div className="saved-memory-top">
                              <span>
                                {categoryIcons[memory.category] || "◇"}{" "}
                                {formatCategory(memory.category)}
                              </span>
                              <span>Active · {memory.confidence}</span>
                            </div>

                            <p>{memory.content}</p>
                            <small>{memory.created_at}</small>
                          </div>
                        ))
                      )}
                    </>
                  )}

                  {memoryTab === "archived" && (
                    <>
                      <h3>Archived memories</h3>

                      {archivedMemoryData.memories.length === 0 ? (
                        <div className="placeholder-panel">
                          <div className="placeholder-icon">◇</div>
                          <strong>No archived memories</strong>
                          <span>
                            Memories you archive will appear here.
                          </span>
                        </div>
                      ) : (
                        archivedMemoryData.memories.map((memory) => (
                          <div
                            className="saved-memory archived-memory"
                            key={memory.id}
                          >
                            <div className="saved-memory-top">
                              <span>
                                {categoryIcons[memory.category] || "◇"}{" "}
                                {formatCategory(memory.category)}
                              </span>
                              <span>Archived</span>
                            </div>

                            <p>{memory.content}</p>
                            <small>{memory.created_at}</small>
                          </div>
                        ))
                      )}
                    </>
                  )}
                </div>
              </div>
            ) : (
              /* KNOWLEDGE BASE VIEW */
              <div className="secondary-view">
                <div className="eyebrow">DOCUMENT INTELLIGENCE</div>
                <h1>Knowledge base</h1>
                <p>
                  Documents indexed and available to Isha through retrieval
                  augmented generation.
                </p>

                <div className="knowledge-dashboard">
                  <div className="knowledge-stats">
                    <div className="dashboard-stat">
                      <span>Indexed chunks</span>
                      <strong>{knowledgeData.total_chunks}</strong>
                    </div>

                    <div className="dashboard-stat">
                      <span>Document sources</span>
                      <strong>{knowledgeData.total_sources}</strong>
                    </div>
                  </div>

                  <h3>Indexed documents</h3>

                  {knowledgeData.sources.length === 0 ? (
                    <div className="placeholder-panel">
                      <div className="placeholder-icon">⌘</div>
                      <strong>No indexed documents found</strong>
                      <span>
                        Add documents to your knowledge base and index them.
                      </span>
                    </div>
                  ) : (
                    knowledgeData.sources.map((source, index) => (
                      <div className="saved-memory" key={index}>
                        <div className="saved-memory-top">
                          <span>▤ Document {index + 1}</span>
                          <span>Indexed</span>
                        </div>
                        <p>{source}</p>
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}
          </section>

          {/* RIGHT INSIGHT PANEL */}
          {memoryOpen && (
            <aside className="insight-panel">
              <div className="panel-heading">
                <div>
                  <span className="eyebrow">PERSONAL CONTEXT</span>
                  <h3>Memory overview</h3>
                </div>
                <span className="memory-symbol">◈</span>
              </div>

              <div className="memory-status">
                <div className="memory-status-top">
                  <span className="status-dot" />
                  MEMORY SYSTEM
                </div>

                <strong>
                  {(memorySummary.active_memories ??
                    memorySummary.total_memories) > 0
                    ? "Memories available"
                    : "Ready to remember"}
                </strong>

                <p>
                  {memorySummary.active_memories ??
                    memorySummary.total_memories}{" "}
                  active memories and{" "}
                  {memorySummary.archived_memories ??
                    archivedMemoryData.total}{" "}
                  archived memories stored in your local SQLite database.
                </p>
              </div>

              <div className="panel-section">
                <div className="panel-section-title">
                  MEMORY CATEGORIES
                  <span>
                    {Object.keys(memorySummary.categories).length
                      .toString()
                      .padStart(2, "0")}
                  </span>
                </div>

                {Object.entries(memorySummary.categories).length === 0 ? (
                  <div className="memory-category">
                    No saved categories yet
                  </div>
                ) : (
                  Object.entries(memorySummary.categories).map(
                    ([name, count]) => (
                      <div className="memory-category" key={name}>
                        <span className="category-icon">
                          {categoryIcons[name] || "◈"}
                        </span>
                        <span>{formatCategory(name)}</span>
                        <span className="category-arrow">{count}</span>
                      </div>
                    )
                  )
                )}
              </div>

              <div className="memory-note">
                <span>✦</span>
                <p>
                  Your memories stay in your local SQLite database.
                </p>
              </div>

              <div className="system-card">
                <span className="eyebrow">SYSTEM STATUS</span>

                <div>
                  <span
                    className="status-dot"
                    style={{
                      background:
                        systemStatus.ollama === "online"
                          ? "#49d6a0"
                          : "#e3ac61",
                    }}
                  />
                  Ollama
                  <strong>{systemStatus.ollama}</strong>
                </div>

                <div>
                  <span
                    className="status-dot"
                    style={{
                      background:
                        systemStatus.backend === "online"
                          ? "#49d6a0"
                          : "#e3ac61",
                    }}
                  />
                  FastAPI
                  <strong>{systemStatus.backend}</strong>
                </div>

                <div>
                  <span
                    className="status-dot"
                    style={{
                      background:
                        knowledgeData.status === "available"
                          ? "#49d6a0"
                          : "#e3ac61",
                    }}
                  />
                  Knowledge base
                  <strong>{knowledgeData.status}</strong>
                </div>

                <div>
                  <span className="status-dot" />
                  SQLite
                  <strong>Local</strong>
                </div>
              </div>
            </aside>
          )}
        </div>
      </main>
    </div>
  );
}

export default App;
