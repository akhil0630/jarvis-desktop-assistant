import { useEffect, useState } from "react";
import { getSystemVitals } from "../services/jarvisApi";

export default function SystemVitals({ backendOnline }) {
  const [vitals, setVitals] = useState({
    cpu: 0,
    ram: 0,
    battery: null,
    charging: false,
  });

  useEffect(() => {
    if (!backendOnline) return;

    let active = true;

    const fetchVitals = async () => {
      try {
        const data = await getSystemVitals();
        if (active) setVitals(data);
      } catch {
        // Ignore transient polling errors
      }
    };

    fetchVitals();
    const interval = setInterval(fetchVitals, 5000);

    return () => {
      active = false;
      clearInterval(interval);
    };
  }, [backendOnline]);

  return (
    <div className="vitals-section">
      <span className="section-label">LIVE SYSTEM VITALS</span>
      <div className="vitals-grid">
        <div className="vital-card">
          <div className="vital-row">
            <span>CPU</span>
            <strong>{vitals.cpu}%</strong>
          </div>
          <div className="vital-bar">
            <div className="vital-fill" style={{ width: `${vitals.cpu}%` }} />
          </div>
        </div>

        <div className="vital-card">
          <div className="vital-row">
            <span>RAM</span>
            <strong>{vitals.ram}%</strong>
          </div>
          <div className="vital-bar">
            <div className="vital-fill" style={{ width: `${vitals.ram}%` }} />
          </div>
        </div>

        {vitals.battery !== null && (
          <div className="vital-card">
            <div className="vital-row">
              <span>BATTERY {vitals.charging ? "⚡" : ""}</span>
              <strong>{vitals.battery}%</strong>
            </div>
            <div className="vital-bar">
              <div
                className="vital-fill"
                style={{ width: `${vitals.battery}%` }}
              />
            </div>
          </div>
        )}
      </div>
    </div>
  );
}