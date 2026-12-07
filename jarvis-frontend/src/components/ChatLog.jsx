import { useEffect, useRef } from "react";

export default function ChatLog({ messages, status }) {
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, status]);

  return (
    <div className="chat-stream">
      {messages.length === 0 ? (
        <div className="empty-console">
          <div className="empty-icon">◈</div>
          <h3>Awaiting Command</h3>
          <p>
            Click the neural core, pick a quick command on the left, or type below
            to interact with your local PC and AI tools.
          </p>
        </div>
      ) : (
        messages.map((msg, idx) => (
          <div key={idx} className={`msg-row ${msg.sender}`}>
            <div className={`msg-card ${msg.sender}`}>
              <div className="msg-meta">
                <span className="msg-author">
                  {msg.sender === "user" ? "OPERATOR" : "J.A.R.V.I.S"}
                </span>
                {msg.action && (
                  <span className="tool-chip">⚡ {msg.action}</span>
                )}
                <span className="msg-time">{msg.time}</span>
              </div>
              <p className="msg-body">{msg.text}</p>
            </div>
          </div>
        ))
      )}

      {status === "thinking" && (
        <div className="msg-row jarvis">
          <div className="msg-card jarvis thinking-card">
            <div className="msg-meta">
              <span className="msg-author">J.A.R.V.I.S</span>
            </div>
            <div className="typing-dots">
              <span />
              <span />
              <span />
            </div>
          </div>
        </div>
      )}

      <div ref={bottomRef} />
    </div>
  );
}