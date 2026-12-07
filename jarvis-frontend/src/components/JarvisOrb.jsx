export default function JarvisOrb({ status, onToggleMic }) {
  const statusConfig = {
    idle: { label: "STANDBY", hint: "Click core or press mic to speak" },
    listening: { label: "LISTENING", hint: "Capturing voice input..." },
    thinking: { label: "PROCESSING", hint: "Routing through Gemini core..." },
    speaking: { label: "RESPONDING", hint: "Audio output active" },
  };

  const current = statusConfig[status] || statusConfig.idle;
  const isWaveActive = status === "listening" || status === "speaking";

  return (
    <div className="orb-stage">
      <button
        type="button"
        className={`neural-orb ${status}`}
        onClick={onToggleMic}
        aria-label="Toggle voice input"
      >
        <span className="ring ring-outer" />
        <span className="ring ring-middle" />
        <span className="ring ring-inner" />
        <span className="orb-nucleus">
          <svg viewBox="0 0 24 24" className="mic-svg" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z" />
            <path d="M19 10v2a7 7 0 0 1-14 0v-2" />
            <line x1="12" y1="19" x2="12" y2="22" />
          </svg>
        </span>
      </button>

      <div className={`waveform ${isWaveActive ? "active" : ""} ${status}`}>
        {[...Array(7)].map((_, i) => (
          <span key={i} className="wave-bar" style={{ animationDelay: `${i * 0.1}s` }} />
        ))}
      </div>

      <div className="orb-readout">
        <span className={`state-pill ${status}`}>{current.label}</span>
        <p className="state-hint">{current.hint}</p>
      </div>
    </div>
  );
}