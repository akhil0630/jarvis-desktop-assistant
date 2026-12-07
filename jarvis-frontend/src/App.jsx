import { useEffect, useRef, useState } from "react";
import JarvisOrb from "./components/JarvisOrb";
import ChatLog from "./components/ChatLog";
import SystemVitals from "./components/SystemVitals";
import { createSpeechRecognizer, speakText } from "./utils/speech";
import {
  checkHealth,
  sendCommand,
  getHistory,
  clearHistory,
} from "./services/jarvisApi";
import "./App.css";

const QUICK_COMMANDS = [
  { label: "System Status", command: "Check my system status" },
  { label: "Current Time", command: "What time is it right now?" },
  { label: "Open Notepad", command: "Open notepad" },
  { label: "Play Music", command: "Play Believer on YouTube" },
  { label: "Show Notes", command: "Show my notes" },
];

function getTimestamp() {
  return new Date().toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });
}

export default function App() {
  const [status, setStatus] = useState("idle"); // idle | listening | thinking | speaking
  const [backendOnline, setBackendOnline] = useState(false);
  const [messages, setMessages] = useState([]);
  const [inputText, setInputText] = useState("");
  const [error, setError] = useState("");
  const [clock, setClock] = useState(new Date());
  const recognitionRef = useRef(null);

  useEffect(() => {
    checkHealth().then((online) => {
      setBackendOnline(online);
      if (online) {
        getHistory()
          .then((saved) => setMessages(saved))
          .catch(() => {});
      }
    });

    const timer = setInterval(() => setClock(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  const handleCommand = async (commandText) => {
    const cleaned = commandText.trim();
    if (!cleaned || status === "thinking") return;

    setError("");
    setMessages((prev) => [
      ...prev,
      { sender: "user", text: cleaned, time: getTimestamp() },
    ]);
    setStatus("thinking");

    try {
      const data = await sendCommand(cleaned);
      setBackendOnline(true);
      setMessages((prev) => [
        ...prev,
        {
          sender: "jarvis",
          text: data.reply,
          action: data.action,
          time: getTimestamp(),
        },
      ]);

      speakText(data.reply, {
        onStart: () => setStatus("speaking"),
        onEnd: () => setStatus("idle"),
      });
    } catch (err) {
      setBackendOnline(false);
      setError(err.message);
      setStatus("idle");
    }
  };

  const handleToggleMic = () => {
    if (status === "listening") {
      recognitionRef.current?.stop();
      setStatus("idle");
      return;
    }

    window.speechSynthesis?.cancel();
    setError("");

    const recognizer = createSpeechRecognizer({
      onResult: (transcript) => handleCommand(transcript),
      onError: (err) => {
        setError(`Mic error: ${err}`);
        setStatus("idle");
      },
      onEnd: () => {
        setStatus((current) => (current === "listening" ? "idle" : current));
      },
    });

    if (!recognizer) {
      setError(
        "Speech Recognition is not supported in this browser. Use Chrome or type below."
      );
      return;
    }

    recognitionRef.current = recognizer;
    setStatus("listening");
    recognizer.start();
  };

  const handleTextSubmit = (e) => {
    e.preventDefault();
    if (!inputText.trim()) return;
    handleCommand(inputText);
    setInputText("");
  };

  const handleClearChat = async () => {
    window.speechSynthesis?.cancel();
    setMessages([]);
    setError("");
    setStatus("idle");

    try {
      await clearHistory();
    } catch {
      // Keep UI cleared even if backend is temporarily unreachable
    }
  };

  return (
    <div className="app-shell">
      <div className="bg-grid" />
      <div className="bg-glow" />

      {/* Top Telemetry Bar */}
      <header className="topbar">
        <div className="brand">
          <span className="brand-dot" />
          <h1>J.A.R.V.I.S</h1>
          <span className="version-tag">v1.4</span>
        </div>

        <div className="topbar-right">
          <span className="live-clock">
            {clock.toLocaleTimeString([], {
              hour: "2-digit",
              minute: "2-digit",
              second: "2-digit",
            })}
          </span>
          <span className={`conn-badge ${backendOnline ? "online" : "offline"}`}>
            <span className="conn-dot" />
            {backendOnline ? "CORE ONLINE" : "CORE OFFLINE"}
          </span>
        </div>
      </header>

      {/* Main Two-Column Command Deck */}
      <main className="dashboard-grid">
        {/* Left Panel: Neural Core, Quick Actions & Live Vitals */}
        <section className="glass-panel core-panel">
          <div className="panel-header">
            <span className="panel-title">NEURAL VOICE CORE</span>
            <span className="panel-code">API // 8000</span>
          </div>

          <JarvisOrb status={status} onToggleMic={handleToggleMic} />

          <div className="quick-section">
            <span className="section-label">QUICK COMMANDS</span>
            <div className="quick-grid">
              {QUICK_COMMANDS.map((item) => (
                <button
                  key={item.label}
                  type="button"
                  className="quick-pill"
                  disabled={status === "thinking"}
                  onClick={() => handleCommand(item.command)}
                >
                  {item.label}
                </button>
              ))}
            </div>
          </div>

          <SystemVitals backendOnline={backendOnline} />

          <div className="telemetry-footer">
            <div className="telemetry-item">
              <span>ENGINE</span>
              <strong>Gemini Flash</strong>
            </div>
            <div className="telemetry-item">
              <span>VOICE I/O</span>
              <strong>Web Speech</strong>
            </div>
            <div className="telemetry-item">
              <span>MEMORY</span>
              <strong>SQLite</strong>
            </div>
          </div>
        </section>

        {/* Right Panel: Conversation Terminal */}
        <section className="glass-panel console-panel">
          <div className="panel-header">
            <span className="panel-title">COMMAND LOG</span>
            <button
              type="button"
              className="clear-btn"
              onClick={handleClearChat}
              disabled={messages.length === 0}
            >
              Clear Log
            </button>
          </div>

          {error && <div className="alert-banner">{error}</div>}

          <ChatLog messages={messages} status={status} />

          <form className="command-bar" onSubmit={handleTextSubmit}>
            <button
              type="button"
              className={`inline-mic ${status === "listening" ? "active" : ""}`}
              onClick={handleToggleMic}
              title="Toggle Voice Input"
            >
              <svg
                viewBox="0 0 24 24"
                width="18"
                height="18"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
              >
                <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z" />
                <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
                <line x1="12" y1="19" x2="12" y2="22" />
              </svg>
            </button>
            <input
              type="text"
              placeholder="Enter a command for JARVIS..."
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
            />
            <button
              type="submit"
              className="send-btn"
              disabled={status === "thinking" || !inputText.trim()}
            >
              Execute
            </button>
          </form>
        </section>
      </main>
    </div>
  );
}