import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { sendCommandStream } from "../services/streamClient";
import "../App.css";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

const NAV_ITEMS = [
  { id: "Dashboard", icon: "⌂" },
  { id: "Chat", icon: "💬" },
  { id: "Voice", icon: "🎙" },
  { id: "Browser", icon: "🌐" },
  { id: "Files", icon: "📁" },
  { id: "Automation", icon: "⚡" },
  { id: "Screenshots", icon: "📷" },
  { id: "Clipboard", icon: "📋" },
  { id: "System Info", icon: "🖥" },
  { id: "Settings", icon: "⚙" },
];

export default function DashboardPage() {
  const { user, token, setUser, logout } = useAuth();
  const navigate = useNavigate();

  const authToken = token || localStorage.getItem("jarvis_token");
  const displayName = user?.full_name || "User";
  const initial = displayName[0].toUpperCase();

  const [activeTab, setActiveTab] = useState("Dashboard");
  const [showRightProfile, setShowRightProfile] = useState(false);

  // ChatGPT-style session state
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [showHistoryList, setShowHistoryList] = useState(false);

  // Inline profile edit fields in the right panel
  const [profileName, setProfileName] = useState(user?.full_name || "");
  const [profileCity, setProfileCity] = useState(user?.city || "Hyderabad");
  const [profileKey, setProfileKey] = useState(user?.gemini_api_key || "");
  const [profileMsg, setProfileMsg] = useState("");
  const [savingProfile, setSavingProfile] = useState(false);

  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [status, setStatus] = useState("idle");
  const [liveStatus, setLiveStatus] = useState("");
  const [vitals, setVitals] = useState({
    cpu_percent: 0,
    ram_percent: 0,
    battery_percent: null,
    battery_plugged: false,
  });
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [backendOnline, setBackendOnline] = useState(false);
  const [activities, setActivities] = useState([
    { label: "JARVIS Core Initialized", time: "Just now" },
  ]);
  const [now, setNow] = useState(new Date());

  const recognitionRef = useRef(null);
  const chatEndRef = useRef(null);
  const [screenshots, setScreenshots] = useState([]);
  const [agentStatus, setAgentStatus] = useState({
    status: "idle",
    step: 0,
    last_action: "",
  });

  // Sync profile form if user context updates
  useEffect(() => {
    if (user) {
      setProfileName(user.full_name || "");
      setProfileCity(user.city || "Hyderabad");
      setProfileKey(user.gemini_api_key || "");
    }
  }, [user]);

  // Clean up speech synthesis & mic recognition on unmount
  useEffect(() => {
    return () => {
      if ("speechSynthesis" in window) {
        window.speechSynthesis.cancel();
      }
      if (recognitionRef.current) {
        recognitionRef.current.stop();
      }
    };
  }, []);

  // Poll per-user autonomous web agent status every 2s
  useEffect(() => {
    if (!authToken) return;
    const pollAgent = async () => {
      try {
        const res = await fetch(`${API_BASE}/api/agent/status`, {
          headers: { Authorization: `Bearer ${authToken}` },
        });
        if (res.ok) setAgentStatus(await res.json());
      } catch {
        // Ignore transient network errors
      }
    };

    pollAgent();
    const id = setInterval(pollAgent, 2000);
    return () => clearInterval(id);
  }, [authToken]);

  const loadScreenshots = useCallback(async () => {
    if (!authToken) return;
    try {
      const res = await fetch(`${API_BASE}/api/screenshots`, {
        headers: { Authorization: `Bearer ${authToken}` },
      });
      if (res.ok) {
        const data = await res.json();
        setScreenshots(data.screenshots || []);
      }
    } catch {
      // Ignore network errors
    }
  }, [authToken]);

  useEffect(() => {
    if (activeTab === "Screenshots") {
      loadScreenshots();
    }
  }, [activeTab, loadScreenshots]);

  // Live clock for footer
  useEffect(() => {
    const t = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  // Track browser Internet status
  useEffect(() => {
    const goOnline = () => setIsOnline(true);
    const goOffline = () => setIsOnline(false);
    window.addEventListener("online", goOnline);
    window.addEventListener("offline", goOffline);
    return () => {
      window.removeEventListener("online", goOnline);
      window.removeEventListener("offline", goOffline);
    };
  }, []);

  // Load user-scoped chat sessions
  const loadSessions = useCallback(async () => {
    if (!authToken) return;
    try {
      const res = await fetch(`${API_BASE}/api/sessions`, {
        headers: { Authorization: `Bearer ${authToken}` },
      });
      if (res.ok) {
        const data = await res.json();
        setSessions(data.sessions || []);
      }
    } catch {
      // Ignore network errors while offline
    }
  }, [authToken]);

  // Reset active chat state when switching accounts
  useEffect(() => {
    setActiveSessionId(null);
    setMessages([]);
    loadSessions();
  }, [authToken, loadSessions]);

  const handleNewChat = () => {
    setActiveSessionId(null);
    setMessages([]);
    setShowHistoryList(false);
    setShowRightProfile(false);
  };

  const handleSelectSession = async (sessionId) => {
    setActiveSessionId(sessionId);
    setShowHistoryList(false);
    setShowRightProfile(false);
    if (!authToken) return;
    try {
      const res = await fetch(`${API_BASE}/api/sessions/${sessionId}/messages`, {
        headers: { Authorization: `Bearer ${authToken}` },
      });
      if (res.ok) {
        const data = await res.json();
        setMessages(data.messages || []);
      }
    } catch {
      // Ignore network errors
    }
  };

  const handleDeleteSession = async (e, sessionId) => {
    e.stopPropagation();
    if (!authToken) return;
    try {
      const res = await fetch(`${API_BASE}/api/sessions/${sessionId}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${authToken}` },
      });
      if (res.ok) {
        setSessions((prev) => prev.filter((s) => s.id !== sessionId));
        if (activeSessionId === sessionId) {
          setActiveSessionId(null);
          setMessages([]);
        }
      }
    } catch {
      // Ignore network errors
    }
  };

  // Poll /api/system every 3s
  useEffect(() => {
    const fetchVitals = async () => {
      try {
        const res = await fetch(`${API_BASE}/api/system`);
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const raw = await res.json();
        const data = raw.vitals || raw.system || raw;

        setVitals({
          cpu_percent: data.cpu_percent ?? data.cpu ?? 0,
          ram_percent:
            data.ram_percent ?? data.ram ?? data.memory_percent ?? data.memory ?? 0,
          battery_percent: data.battery_percent ?? data.battery ?? null,
          battery_plugged:
            data.battery_plugged ??
            data.plugged ??
            data.charging ??
            data.is_charging ??
            false,
        });
        setBackendOnline(true);
      } catch {
        setBackendOnline(false);
      }
    };

    fetchVitals();
    const id = setInterval(fetchVitals, 3000);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, liveStatus, showRightProfile, showHistoryList]);

  const speakText = (text) => {
    if (!("speechSynthesis" in window) || !text) {
      setStatus("idle");
      return;
    }
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.onstart = () => setStatus("speaking");
    utterance.onend = () => setStatus("idle");
    utterance.onerror = () => setStatus("idle");
    window.speechSynthesis.speak(utterance);
  };

  const handleSendCommand = async (rawText) => {
    const text = rawText.trim();
    if (!text) return;

    setShowRightProfile(false);
    setShowHistoryList(false);
    const timeStr = new Date().toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    });
    setMessages((prev) => [...prev, { sender: "user", text, time: timeStr }]);
    setActivities((prev) => [{ label: text, time: timeStr }, ...prev].slice(0, 4));
    setStatus("thinking");
    setLiveStatus("Connecting to JARVIS...");

    try {
      await sendCommandStream({
        apiBase: API_BASE,
        token: authToken,
        text,
        sessionId: activeSessionId,
        onEvent: (event) => {
          if (event.type === "status" || event.type === "tool_done") {
            setLiveStatus(event.message);
          } else if (event.type === "final") {
            setLiveStatus("");
            const reply = event.reply || "Done.";
            const action = event.action || "gemini";

            if (event.session_id && event.session_id !== activeSessionId) {
              setActiveSessionId(event.session_id);
              loadSessions();
            }

            setMessages((prev) => [
              ...prev,
              { sender: "jarvis", text: reply, action, time: timeStr },
            ]);
            speakText(reply);
          } else if (event.type === "error") {
            setLiveStatus("");
            setMessages((prev) => [
              ...prev,
              {
                sender: "jarvis",
                text: event.message || "Agent error.",
                action: "error",
                time: timeStr,
              },
            ]);
            setStatus("idle");
          }
        },
      });
    } catch (err) {
      setLiveStatus("");
      setMessages((prev) => [
        ...prev,
        {
          sender: "jarvis",
          text: `Connection error: ${err.message}`,
          action: "error",
          time: timeStr,
        },
      ]);
      setStatus("idle");
    }
  };

  const handleFormSubmit = (e) => {
    e.preventDefault();
    const text = input;
    setInput("");
    handleSendCommand(text);
  };

  const handleToggleMic = () => {
    const SpeechRecognition =
      window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      alert(
        "Speech recognition is not supported in this browser. Use Edge or Chrome."
      );
      return;
    }

    if (status === "listening" && recognitionRef.current) {
      recognitionRef.current.stop();
      setStatus("idle");
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.lang = "en-US";
    recognition.interimResults = false;
    recognition.onstart = () => setStatus("listening");
    recognition.onresult = (event) => {
      handleSendCommand(event.results[0][0].transcript);
    };
    recognition.onerror = () => setStatus("idle");
    recognition.onend = () =>
      setStatus((prev) => (prev === "listening" ? "idle" : prev));

    recognitionRef.current = recognition;
    recognition.start();
  };

  const handleSaveInlineProfile = async (e) => {
    e.preventDefault();
    setProfileMsg("");
    setSavingProfile(true);
    try {
      const res = await fetch(`${API_BASE}/api/auth/me`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${authToken}`,
        },
        body: JSON.stringify({
          full_name: profileName,
          city: profileCity,
          gemini_api_key: profileKey,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Save failed");
      setUser(data.user);
      setProfileMsg("Saved!");
    } catch (err) {
      setProfileMsg(err.message);
    } finally {
      setSavingProfile(false);
    }
  };

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  const cpu = Math.round(vitals.cpu_percent ?? 0);
  const ram = Math.round(vitals.ram_percent ?? 0);
  const battery =
    vitals.battery_percent != null ? Math.round(vitals.battery_percent) : null;

  return (
    <div className="stark-shell">
      <div className="stark-workspace">
        {/* LEFT SIDEBAR */}
        <aside className="hud-card sidebar">
          <div>
            <div className="brand-header">
              <div className="mini-reactor">
                <div className="mini-reactor-tri" />
              </div>
              <div className="brand-title">
                <h1>JARVIS</h1>
                <span>Your AI Assistant</span>
              </div>
            </div>

            <nav className="nav-list">
              {NAV_ITEMS.map((item) => (
                <button
                  key={item.id}
                  className={`nav-item ${activeTab === item.id ? "active" : ""}`}
                  onClick={() => setActiveTab(item.id)}
                >
                  <span>{item.icon}</span>
                  <span>{item.id}</span>
                </button>
              ))}
            </nav>
          </div>

          {/* BOTTOM OF LEFT SIDEBAR: JARVIS Pro + User Profile Card */}
          <div className="sidebar-bottom-stack">
            <div className="pro-badge">
              <strong>JARVIS Pro</strong>
              <span>Always at your service</span>
            </div>

            <Link
              to="/profile"
              className="sidebar-profile-card"
              title="Open Full User Profile"
            >
              <div className="avatar-circle">{initial}</div>
              <div className="sidebar-profile-info">
                <strong>{displayName}</strong>
                <span>User Profile • {user?.city || "Configure"}</span>
              </div>
              <span style={{ color: "#7dd3fc", fontSize: "0.85rem" }}>⚙</span>
            </Link>
          </div>
        </aside>

        {/* CENTER COMMAND STAGE */}
        <main className="center-stage">
          <div className="top-status-row">
            {liveStatus && (
              <div
                className="hud-card"
                style={{
                  padding: "8px 14px",
                  borderColor: "#00e5ff",
                  fontSize: "0.8rem",
                  color: "#7dd3fc",
                }}
              >
                ⚡ <strong>Telemetry:</strong> {liveStatus}
              </div>
            )}
            {agentStatus.status === "running" && (
              <div
                className="hud-card"
                style={{
                  padding: "8px 14px",
                  borderColor: "#00e5ff",
                  fontSize: "0.8rem",
                  color: "#7dd3fc",
                }}
              >
                🤖 <strong>Web Agent (Step {agentStatus.step}):</strong>{" "}
                {agentStatus.last_action}
              </div>
            )}
            <div className="online-pill">
              <span className="online-dot" />
              <span>Online</span>
              <span style={{ opacity: 0.4 }}>|</span>
              <span>
                {status === "idle" ? "Ready to Assist" : status.toUpperCase()}
              </span>
            </div>
          </div>

          {/* System Status | Arc Reactor | Connectivity */}
          <div className="hero-grid">
            <div className="hud-card stat-card">
              <div className="card-heading">📈 System Status</div>
              <div className="metric-row">
                <div className="metric-label">
                  <span>CPU</span>
                  <span>{cpu}%</span>
                </div>
                <div className="metric-track">
                  <div className="metric-fill cpu" style={{ width: `${cpu}%` }} />
                </div>
              </div>
              <div className="metric-row">
                <div className="metric-label">
                  <span>RAM</span>
                  <span>{ram}%</span>
                </div>
                <div className="metric-track">
                  <div className="metric-fill ram" style={{ width: `${ram}%` }} />
                </div>
              </div>
            </div>

            <div className="reactor-center">
              <div className={`reactor-rings ${status}`} onClick={handleToggleMic}>
                <div className="reactor-outer" />
                <div className="reactor-inner" />
                <div className="reactor-core">
                  <div className="reactor-tri" />
                  <span>JARVIS</span>
                </div>
              </div>
            </div>

            <div className="hud-card stat-card">
              <div className="card-heading">📶 Connectivity</div>
              <div
                className="conn-status"
                style={{ color: isOnline ? "#34d399" : "#ef4444" }}
              >
                ● {isOnline ? "Internet Connected" : "Internet Offline"}
              </div>
              <div
                style={{
                  fontSize: "0.75rem",
                  color: backendOnline ? "#7dd3fc" : "#f59e0b",
                }}
              >
                ● {backendOnline ? "JARVIS Backend Online" : "Backend Unreachable"}
              </div>
              <div className="metric-row">
                <div className="metric-label">
                  <span>Battery {vitals.battery_plugged ? "⚡" : ""}</span>
                  <span>{battery !== null ? `${battery}%` : "N/A"}</span>
                </div>
                <div className="metric-track">
                  <div
                    className="metric-fill bat"
                    style={{ width: `${battery ?? 0}%` }}
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Greeting + Voice Waveform */}
          <div className="greeting-banner">
            <h2>Hello {displayName}! 👋</h2>
            <p>How can I help you today?</p>
          </div>

          <div className="voice-dock">
            <div
              className={`waveform-row ${
                status === "listening" || status === "speaking" ? "active" : ""
              }`}
            >
              <div className="wave-bars">
                {Array.from({ length: 12 }).map((_, i) => (
                  <span key={`l-${i}`} className="wave-bar" />
                ))}
              </div>

              <button
                className={`mic-orb-btn ${status === "listening" ? "listening" : ""}`}
                onClick={handleToggleMic}
                aria-label="Toggle Voice"
              >
                🎙
              </button>

              <div className="wave-bars">
                {Array.from({ length: 12 }).map((_, i) => (
                  <span key={`r-${i}`} className="wave-bar" />
                ))}
              </div>
            </div>
            <span className="mic-hint">Tap mic or say "Hey JARVIS"</span>
          </div>

          {/* Recent Activities */}
          <div className="hud-card recent-card">
            <div className="card-heading">🕒 Recent Activities</div>
            <div className="recent-list">
              {activities.map((act, idx) => (
                <div key={idx} className="recent-item">
                  <span>⚡ {act.label}</span>
                  <span className="recent-time">{act.time}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Quick Actions Dock */}
          <div className="hud-card quick-actions-bar">
            <span className="quick-label">⚡ Quick Actions</span>
            <button
              className="quick-pill"
              onClick={() => handleSendCommand("open youtube")}
            >
              ▶ Open YouTube
            </button>
            <button
              className="quick-pill"
              onClick={() => handleSendCommand("take a screenshot")}
            >
              📷 Take Screenshot
            </button>
            <button
              className="quick-pill"
              onClick={() => handleSendCommand("what is the weather")}
            >
              ☁ Check Weather
            </button>
            <button
              className="quick-pill"
              onClick={() => handleSendCommand("coding mode")}
            >
              💻 Coding Mode
            </button>
          </div>
        </main>

        {/* RIGHT PANEL: CHAT, SESSION HISTORY, OR INLINE USER PROFILE */}
        <section className="hud-card chat-sidebar">
          <div className="chat-top">
            <h3>
              {showRightProfile
                ? "👤 User Profile"
                : showHistoryList
                ? "🕒 Chat History"
                : "💬 Chat with JARVIS"}
            </h3>

            <button
              type="button"
              className={`user-chip-btn ${showRightProfile ? "active" : ""}`}
              onClick={() => {
                setProfileMsg("");
                setShowHistoryList(false);
                setShowRightProfile((prev) => !prev);
              }}
              title="Toggle User Profile"
            >
              <div className="avatar-circle">{initial}</div>
              <span>{displayName}</span>
            </button>
          </div>

          {/* ChatGPT-style New Chat & History Toolbar */}
          {!showRightProfile && (
            <div style={{ display: "flex", gap: 8 }}>
              <button
                type="button"
                className="quick-pill"
                style={{ flex: 1, textAlign: "center" }}
                onClick={handleNewChat}
              >
                + New Chat
              </button>
              <button
                type="button"
                className="quick-pill"
                style={{
                  flex: 1,
                  textAlign: "center",
                  borderColor: showHistoryList ? "#00e5ff" : undefined,
                  background: showHistoryList
                    ? "rgba(0, 229, 255, 0.18)"
                    : undefined,
                }}
                onClick={() => {
                  loadSessions();
                  setShowHistoryList((prev) => !prev);
                }}
              >
                {showHistoryList
                  ? "← Back to Chat"
                  : `🕒 History (${sessions.length})`}
              </button>
            </div>
          )}

          {showRightProfile ? (
            <div className="right-profile-drawer">
              <div className="right-profile-banner">
                <div
                  className="avatar-circle"
                  style={{ width: 44, height: 44, fontSize: "1.1rem" }}
                >
                  {initial}
                </div>
                <h4>{displayName}</h4>
                <span>{user?.email}</span>
              </div>

              <form
                onSubmit={handleSaveInlineProfile}
                style={{ display: "flex", flexDirection: "column", gap: 10 }}
              >
                <div className="drawer-field">
                  <label>Display Name</label>
                  <input
                    type="text"
                    required
                    value={profileName}
                    onChange={(e) => setProfileName(e.target.value)}
                  />
                </div>

                <div className="drawer-field">
                  <label>Default City</label>
                  <input
                    type="text"
                    value={profileCity}
                    onChange={(e) => setProfileCity(e.target.value)}
                  />
                </div>

                <div className="drawer-field">
                  <label>Personal Gemini API Key (Optional)</label>
                  <input
                    type="password"
                    value={profileKey}
                    onChange={(e) => setProfileKey(e.target.value)}
                    placeholder="AIza..."
                  />
                </div>

                {profileMsg && (
                  <div
                    style={{
                      fontSize: "0.78rem",
                      color: "#6ee7b7",
                      textAlign: "center",
                    }}
                  >
                    {profileMsg}
                  </div>
                )}

                <div className="drawer-actions">
                  <button
                    type="submit"
                    className="drawer-btn-save"
                    disabled={savingProfile}
                  >
                    {savingProfile ? "Saving..." : "Save Profile"}
                  </button>
                  <Link to="/profile" className="drawer-btn-secondary">
                    Open Full Profile Page ↗
                  </Link>
                  <button
                    type="button"
                    className="drawer-btn-secondary"
                    onClick={() => setShowRightProfile(false)}
                  >
                    ← Back to Chat
                  </button>
                  <button
                    type="button"
                    className="drawer-btn-logout"
                    onClick={handleLogout}
                  >
                    Log Out
                  </button>
                </div>
              </form>
            </div>
          ) : showHistoryList ? (
            <div className="chat-feed">
              {sessions.length === 0 ? (
                <div className="bubble-row jarvis">
                  <div className="bubble">
                    No saved chats yet. Start a conversation!
                  </div>
                </div>
              ) : (
                sessions.map((s) => (
                  <div
                    key={s.id}
                    onClick={() => handleSelectSession(s.id)}
                    style={{
                      display: "flex",
                      alignItems: "center",
                      justifyContent: "space-between",
                      gap: 8,
                      padding: "10px 12px",
                      borderRadius: 10,
                      cursor: "pointer",
                      background:
                        activeSessionId === s.id
                          ? "rgba(0, 229, 255, 0.18)"
                          : "rgba(15, 28, 54, 0.78)",
                      border:
                        activeSessionId === s.id
                          ? "1px solid #00e5ff"
                          : "1px solid rgba(56, 189, 248, 0.22)",
                    }}
                  >
                    <div style={{ minWidth: 0, flex: 1 }}>
                      <div
                        style={{
                          fontSize: "0.83rem",
                          color: "#f8fafc",
                          whiteSpace: "nowrap",
                          overflow: "hidden",
                          textOverflow: "ellipsis",
                        }}
                      >
                        💬 {s.title}
                      </div>
                      <div
                        style={{
                          fontSize: "0.68rem",
                          color: "#64748b",
                          marginTop: 2,
                        }}
                      >
                        {s.created_at}
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={(e) => handleDeleteSession(e, s.id)}
                      title="Delete chat"
                      style={{
                        background: "transparent",
                        border: "none",
                        color: "#fca5a5",
                        cursor: "pointer",
                        fontSize: "0.85rem",
                        padding: "2px 6px",
                      }}
                    >
                      ✕
                    </button>
                  </div>
                ))
              )}
            </div>
          ) : (
            <>
              <div className="chat-feed">
                {messages.length === 0 && (
                  <div className="bubble-row jarvis">
                    <div className="bubble">
                      Systems online. Ready for your command, {displayName}.
                    </div>
                  </div>
                )}
                {messages.map((msg, idx) => {
                  const isUser = msg.sender === "user" || msg.role === "user";
                  return (
                    <div
                      key={msg.id ?? idx}
                      className={`bubble-row ${isUser ? "user" : "jarvis"}`}
                    >
                      <div className="bubble">{msg.text ?? msg.content}</div>
                      <span className="bubble-meta">
                        {msg.action ? `${msg.action} • ` : ""}
                        {msg.time || ""}
                      </span>
                    </div>
                  );
                })}
                {liveStatus && (
                  <div className="bubble-row jarvis">
                    <div
                      className="bubble"
                      style={{ borderColor: "#00e5ff", color: "#7dd3fc" }}
                    >
                      ⚡ {liveStatus}
                    </div>
                  </div>
                )}
                <div ref={chatEndRef} />
              </div>

              <form className="chat-input-box" onSubmit={handleFormSubmit}>
                <input
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  placeholder="Type a message..."
                />
                <button className="chat-send-btn" type="submit">
                  ➤
                </button>
              </form>
            </>
          )}
        </section>
      </div>

      {/* BOTTOM FOOTER */}
      <footer className="stark-footer">
        <span>JARVIS • Smarter. Faster. Always with you.</span>
        <span>
          {now.toLocaleDateString(undefined, {
            month: "short",
            day: "numeric",
            year: "numeric",
          })}{" "}
          |{" "}
          {now.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
        </span>
      </footer>
    </div>
  );
}