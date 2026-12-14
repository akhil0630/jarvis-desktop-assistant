import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import "./AuthPages.css";

const FEATURES = [
  {
    id: "local-router",
    title: "⚡ Local-First Automation",
    description:
      "Instant regex command routing for volume, media, files, screenshots, and custom routines with zero API latency.",
  },
  {
    id: "web-agent",
    title: "🤖 Autonomous Web Agent & SSE",
    description:
      "Live streamed command telemetry paired with isolated per-user Playwright browser automation powered by Gemini.",
  },
  {
    id: "vitals",
    title: "📊 Live System Telemetry",
    description:
      "Real-time CPU, RAM, battery, and connectivity monitoring built directly into your glassmorphic HUD.",
  },
  {
    id: "security",
    title: "🔐 Secure Multi-User Profiles",
    description:
      "Bcrypt password hashing, JWT sessions, SMTP OTP password resets, and isolated notes, chats, and API keys per user.",
  },
];

export default function HomePage() {
  const { isAuthenticated, user, loading } = useAuth();
  const firstName = user?.full_name?.trim().split(/\s+/)[0];

  return (
    <div className="home-shell">
      <header className="hud-card home-nav">
        <div className="brand-header" style={{ padding: 0 }}>
          <div className="mini-reactor" aria-hidden="true">
            <div className="mini-reactor-tri" />
          </div>
          <div className="brand-title">
            <h1>JARVIS</h1>
            <span>Local-First AI Workspace</span>
          </div>
        </div>

        <nav className="home-nav-actions" aria-label="Primary navigation">
          {loading ? (
            <span style={{ color: "#7dd3fc", fontSize: "0.85rem" }}>
              Syncing...
            </span>
          ) : isAuthenticated ? (
            <Link to="/dashboard" className="btn-primary">
              {firstName ? `Open HUD (${firstName})` : "Open HUD"}
            </Link>
          ) : (
            <>
              <Link to="/login" className="btn-ghost">
                Log In
              </Link>
              <Link to="/register" className="btn-primary">
                Get Started
              </Link>
            </>
          )}
        </nav>
      </header>

      <main className="home-hero">
        <span className="home-badge">Zero-Quota Local Router + Gemini AI</span>
        <h1>
          Your Personal <span>AI Command Center</span> for Desktop Productivity
        </h1>
        <p>
          Control system apps, run autonomous browser tasks, monitor live hardware
          vitals, and converse with Gemini AI—all from a private, multi-user Stark
          HUD.
        </p>

        <div className="home-cta-row">
          <Link
            to={isAuthenticated ? "/dashboard" : "/register"}
            className="btn-primary"
          >
            {isAuthenticated ? "Launch Dashboard" : "Create Free Account"}
          </Link>
          {!loading && !isAuthenticated && (
            <Link to="/login" className="btn-ghost">
              Sign In to Workspace
            </Link>
          )}
        </div>

        <section className="feature-cards" aria-label="Core capabilities">
          {FEATURES.map((feature) => (
            <div key={feature.id} className="hud-card feature-card">
              <h3>{feature.title}</h3>
              <p>{feature.description}</p>
            </div>
          ))}
        </section>
      </main>
    </div>
  );
}