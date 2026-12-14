export default function JarvisOrb({ status = "idle", onClick }) {
  const safeStatus = (status || "idle").toLowerCase();

  const handleKeyDown = (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      onClick?.();
    }
  };

  return (
    <div className="orb-stage">
      <div
        className={`stark-orb-wrapper ${safeStatus}`}
        onClick={onClick}
        onKeyDown={handleKeyDown}
        role="button"
        tabIndex={0}
        aria-pressed={safeStatus === "listening"}
        aria-label="Toggle JARVIS voice input"
      >
        <div className="stark-orb-ring" />
        <div className="stark-orb-ring inner" />
        <div className="stark-orb-core" />
      </div>
      <span className="orb-state-label">
        STATUS // {safeStatus.toUpperCase()}
      </span>
    </div>
  );
}