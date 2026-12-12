export default function SystemVitals({ vitals }) {
  if (!vitals) {
    return <div className="vitals-bar">Telemetry offline</div>;
  }

  const cpu = Math.round(vitals.cpu_percent ?? 0);
  const ram = Math.round(vitals.ram_percent ?? 0);
  const battery = vitals.battery_percent != null ? Math.round(vitals.battery_percent) : null;

  return (
    <div className="vitals-bar">
      <div className="vital-item">
        <div className="vital-head">
          <span>CPU</span>
          <span>{cpu}%</span>
        </div>
        <div className="vital-track">
          <div className={`vital-fill ${cpu > 80 ? "warn" : ""}`} style={{ width: `${cpu}%` }} />
        </div>
      </div>

      <div className="vital-item">
        <div className="vital-head">
          <span>RAM</span>
          <span>{ram}%</span>
        </div>
        <div className="vital-track">
          <div className={`vital-fill ${ram > 85 ? "warn" : ""}`} style={{ width: `${ram}%` }} />
        </div>
      </div>

      {battery !== null && (
        <div className="vital-item">
          <div className="vital-head">
            <span>BAT {vitals.battery_plugged ? "⚡" : ""}</span>
            <span>{battery}%</span>
          </div>
          <div className="vital-track">
            <div className={`vital-fill ${battery < 20 ? "warn" : ""}`} style={{ width: `${battery}%` }} />
          </div>
        </div>
      )}
    </div>
  );
}