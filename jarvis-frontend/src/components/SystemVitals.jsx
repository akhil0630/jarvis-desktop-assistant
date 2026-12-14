const clampPercent = (val) => Math.max(0, Math.min(100, Math.round(val)));

export default function SystemVitals({ vitals }) {
  if (!vitals) {
    return <div className="vitals-bar">Telemetry offline</div>;
  }

  const rawCpu = vitals.cpu ?? vitals.cpu_percent ?? 0;
  const rawRam = vitals.ram ?? vitals.ram_percent ?? 0;
  const rawBattery = vitals.battery ?? vitals.battery_percent;
  const isCharging = Boolean(vitals.charging ?? vitals.battery_plugged);

  const cpu = clampPercent(rawCpu);
  const ram = clampPercent(rawRam);
  const battery = rawBattery != null ? clampPercent(rawBattery) : null;

  return (
    <div className="vitals-bar">
      <div className="vital-item">
        <div className="vital-head">
          <span>CPU</span>
          <span>{cpu}%</span>
        </div>
        <div className="vital-track">
          <div
            className={`vital-fill ${cpu > 80 ? "warn" : ""}`}
            style={{ width: `${cpu}%` }}
          />
        </div>
      </div>

      <div className="vital-item">
        <div className="vital-head">
          <span>RAM</span>
          <span>{ram}%</span>
        </div>
        <div className="vital-track">
          <div
            className={`vital-fill ${ram > 85 ? "warn" : ""}`}
            style={{ width: `${ram}%` }}
          />
        </div>
      </div>

      {battery !== null && (
        <div className="vital-item">
          <div className="vital-head">
            <span>BAT {isCharging ? "⚡" : ""}</span>
            <span>{battery}%</span>
          </div>
          <div className="vital-track">
            <div
              className={`vital-fill ${battery < 20 && !isCharging ? "warn" : ""}`}
              style={{ width: `${battery}%` }}
            />
          </div>
        </div>
      )}
    </div>
  );
}