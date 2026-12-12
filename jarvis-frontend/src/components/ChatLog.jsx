import { useEffect, useRef } from "react";

export default function ChatLog({ messages = [] }) {
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  return (
    <div className="chat-messages">
      {messages.length === 0 && (
        <div className="msg-bubble jarvis">
          Systems online. Speak or type a command to begin.
        </div>
      )}

      {messages.map((msg, idx) => {
        const isUser = msg.sender === "user" || msg.role === "user";
        const isLocal = msg.action && msg.action.startsWith("local:");
        return (
          <div key={idx} className={`msg-bubble ${isUser ? "user" : "jarvis"}`}>
            <div>{msg.text}</div>
            {!isUser && msg.action && (
              <span className={`msg-badge ${isLocal ? "local" : "gemini"}`}>
                {isLocal ? `⚡ ${msg.action}` : `✨ ${msg.action}`}
              </span>
            )}
          </div>
        );
      })}
      <div ref={endRef} />
    </div>
  );
}