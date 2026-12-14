import { useEffect, useRef } from "react";

export default function ChatLog({ messages = [], liveStatus = "" }) {
  const endRef = useRef(null);

  useEffect(() => {
    if (messages.length > 0 || liveStatus) {
      endRef.current?.scrollIntoView({ behavior: "smooth", block: "end" });
    }
  }, [messages, liveStatus]);

  return (
    <div className="chat-messages" role="log" aria-live="polite">
      {messages.length === 0 && !liveStatus && (
        <div className="msg-bubble jarvis">
          Systems online. Speak or type a command to begin.
        </div>
      )}

      {messages.map((msg, idx) => {
        const isUser = msg.sender === "user" || msg.role === "user";
        const action = msg.action || "";
        const isLocal = action === "local" || action.startsWith("local:");
        const isAgent = action.startsWith("agent:");
        const isError = action === "error";

        const badgeClass = isLocal
          ? "local"
          : isError
          ? "error"
          : isAgent
          ? "agent"
          : "gemini";

        const badgeIcon = isLocal
          ? "⚡"
          : isError
          ? "⚠️"
          : isAgent
          ? "🛠️"
          : "✨";

        return (
          <div
            key={msg.id ?? idx}
            className={`msg-bubble ${isUser ? "user" : "jarvis"}`}
          >
            <div>{msg.text ?? msg.content}</div>
            {!isUser && action && (
              <span className={`msg-badge ${badgeClass}`}>
                {`${badgeIcon} ${action}`}
              </span>
            )}
          </div>
        );
      })}

      {liveStatus && (
        <div className="msg-bubble jarvis status-bubble">
          <div>{liveStatus}</div>
        </div>
      )}

      <div ref={endRef} />
    </div>
  );
}