import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import "./AuthPages.css";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export default function ProfilePage() {
  const { user, token, setUser, logout } = useAuth();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState(user?.full_name || "");
  const [city, setCity] = useState(user?.city || "Hyderabad");
  const [geminiApiKey, setGeminiApiKey] = useState(user?.gemini_api_key || "");
  const [statusMsg, setStatusMsg] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const handleSave = async (e) => {
    e.preventDefault();
    setError("");
    setStatusMsg("");
    setSaving(true);

    try {
      const res = await fetch(`${API_BASE}/api/auth/me`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          full_name: fullName,
          city,
          gemini_api_key: geminiApiKey,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to update profile");

      setUser(data.user);
      setStatusMsg("Profile saved successfully.");
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="auth-shell">
      <div className="hud-card auth-card" style={{ maxWidth: "480px" }}>
        <div className="auth-header">
          <div className="avatar-circle" style={{ width: 52, height: 52, fontSize: "1.3rem" }}>
            {(user?.full_name?.[0] || "U").toUpperCase()}
          </div>
          <h2>User Profile</h2>
          <p>{user?.email}</p>
        </div>

        {error && <div className="auth-alert error">{error}</div>}
        {statusMsg && <div className="auth-alert success">{statusMsg}</div>}

        <form className="auth-form" onSubmit={handleSave}>
          <div className="form-group">
            <label>Display Name</label>
            <input
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
            />
          </div>

          <div className="form-group">
            <label>Default City (for Weather Briefings)</label>
            <input
              type="text"
              value={city}
              onChange={(e) => setCity(e.target.value)}
              placeholder="Hyderabad"
            />
          </div>

          <div className="form-group">
            <label>Personal Gemini API Key (Optional BYOK)</label>
            <input
              type="password"
              value={geminiApiKey}
              onChange={(e) => setGeminiApiKey(e.target.value)}
              placeholder="AIza..."
            />
          </div>

          <button className="btn-primary" type="submit" disabled={saving}>
            {saving ? "Saving..." : "Save Changes"}
          </button>
        </form>

        <div className="auth-links" style={{ marginTop: "6px" }}>
          <Link to="/dashboard">← Back to JARVIS HUD</Link>
          <a
            href="#logout"
            style={{ color: "#fca5a5" }}
            onClick={(e) => {
              e.preventDefault();
              handleLogout();
            }}
          >
            Log Out
          </a>
        </div>
      </div>
    </div>
  );
}