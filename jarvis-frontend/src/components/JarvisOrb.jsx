export default function JarvisOrb({ status = "idle", onClick }) {
  return (
    <div className="orb-stage">
      <div
        className={`stark-orb-wrapper ${status}`}
        onClick={onClick}
        role="button"
        tabIndex={0}
        aria-label="Toggle JARVIS voice input"
      >
        <div className="stark-orb-ring" />
        <div className="stark-orb-ring inner" />
        <div className="stark-orb-core" />
      </div>
      <span className="orb-state-label">STATUS // {status.toUpperCase()}</span>
    </div>
  );
}