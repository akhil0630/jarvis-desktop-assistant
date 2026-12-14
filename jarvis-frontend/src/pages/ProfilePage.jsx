import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import "./AuthPages.css";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export default function ProfilePage() {
  const { user, token, setUser, logout } = useAuth();
  const navigate = useNavigate();

  const authToken = token || localStorage.getItem("jarvis_token");

  const [fullName, setFullName] = useState(user?.full_name || "");
  const [city, setCity] = useState(user?.city || "Hyderabad");
  const [geminiApiKey, setGeminiApiKey] = useState(user?.gemini_api_key || "");
  const [showKey, setShowKey] = useState(false);
  const [statusMsg, setStatusMsg] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  // Sync form fields if user context hydrates or updates
  useEffect(() => {
    if (user) {
      setFullName(user.full_name || "");
      setCity(user.city || "Hyderabad");
      setGeminiApiKey(user.gemini_api_key || "");
    }
  }, [user]);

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
          Authorization: `Bearer ${authToken}`,
        },
        body: JSON.stringify({
          full_name: fullName.trim(),
          city: city.trim(),
          gemini_api_key: geminiApiKey.trim(),
        }),
      });

      const data = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(data.detail || "Failed to update profile");

      setUser(data.user ?? data);
      setStatusMsg("Profile saved successfully.");
    } catch (err) {
      setError(
        err.message === "Failed to fetch"
          ? "Cannot reach JARVIS backend. Make sure FastAPI is running."
          : err.message
      );
    } finally {
      setSaving(false);
    }
  };

  const handleLogout = () => {
    logout();
    navigate("/login", { replace: true });
  };

  return (
    <div className="auth-shell">
      <div className="hud-card auth-card" style={{ maxWidth: "480px" }}>
        <div className="auth-header">
          <div
            className="avatar-circle"
            style={{ width: 52, height: 52, fontSize: "1.3rem" }}
          >
            {(fullName?.[0] || user?.full_name?.[0] || "U").toUpperCase()}
          </div>
          <h2>User Profile</h2>
          <p>{user?.email}</p>
        </div>

        {error && (
          <div className="auth-alert error" role="alert">
            {error}
          </div>
        )}
        {statusMsg && (
          <div className="auth-alert success" role="status">
            {statusMsg}
          </div>
        )}

        <form className="auth-form" onSubmit={handleSave}>
          <div className="form-group">
            <label htmlFor="profile-name">Display Name</label>
            <input
              id="profile-name"
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
            />
          </div>

          <div className="form-group">
            <label htmlFor="profile-city">
              Default City (for Weather Briefings)
            </label>
            <input
              id="profile-city"
              type="text"
              value={city}
              onChange={(e) => setCity(e.target.value)}
              placeholder="Hyderabad"
            />
          </div>

          <div className="form-group">
            <label htmlFor="profile-api-key">
              Personal Gemini API Key (Optional BYOK)
            </label>
            <div style={{ display: "flex", gap: "8px" }}>
              <input
                id="profile-api-key"
                type={showKey ? "text" : "password"}
                autoComplete="off"
                value={geminiApiKey}
                onChange={(e) => setGeminiApiKey(e.target.value)}
                placeholder="AIza..."
                style={{ flex: 1 }}
              />
              <button
                type="button"
                className="btn-ghost"
                onClick={() => setShowKey((prev) => !prev)}
                style={{ padding: "0 12px", fontSize: "0.8rem" }}
              >
                {showKey ? "Hide" : "Show"}
              </button>
            </div>
          </div>

          <button className="btn-primary" type="submit" disabled={saving}>
            {saving ? "Saving..." : "Save Changes"}
          </button>
        </form>

        <div className="auth-links" style={{ marginTop: "6px" }}>
          <Link to="/dashboard">← Back to JARVIS HUD</Link>
          <button
            type="button"
            onClick={handleLogout}
            style={{
              background: "transparent",
              border: "none",
              color: "#fca5a5",
              cursor: "pointer",
              fontSize: "inherit",
              padding: 0,
            }}
          >
            Log Out
          </button>
        </div>
      </div>
    </div>
  );
}