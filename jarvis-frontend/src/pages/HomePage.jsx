import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import "./AuthPages.css";

export default function HomePage() {
  const { isAuthenticated, user } = useAuth();

  return (
    <div className="home-shell">
      <header className="hud-card home-nav">
        <div className="brand-header" style={{ padding: 0 }}>
          <div className="mini-reactor">
            <div className="mini-reactor-tri" />
          </div>
          <div className="brand-title">
            <h1>JARVIS</h1>
            <span>Local-First AI Workspace</span>
          </div>
        </div>

        <div className="home-nav-actions">
          {isAuthenticated ? (
            <Link to="/dashboard" className="btn-primary">
              Open HUD ({user?.full_name})
            </Link>
          ) : (
            <>
              <Link to="/login" className="btn-ghost">Log In</Link>
              <Link to="/register" className="btn-primary">Get Started</Link>
            </>
          )}
        </div>
      </header>

      <main className="home-hero">
        <span className="home-badge">Zero-Quota Local Router + Gemini AI</span>
        <h1>
          Your Personal <span>AI Command Center</span> for Desktop Productivity
        </h1>
        <p>
          Control system apps, automate multi-step routines, monitor live hardware vitals,
          and converse with Gemini AI—all from a private, multi-user Stark HUD.
        </p>

        <div className="home-cta-row">
          <Link to={isAuthenticated ? "/dashboard" : "/register"} className="btn-primary">
            {isAuthenticated ? "Launch Dashboard" : "Create Free Account"}
          </Link>
          {!isAuthenticated && (
            <Link to="/login" className="btn-ghost">
              Sign In to Workspace
            </Link>
          )}
        </div>

        <div className="feature-cards">
          <div className="hud-card feature-card">
            <h3>⚡ Local-First Automation</h3>
            <p>Instant regex command routing for volume, files, screenshots, and custom routines with zero API latency.</p>
          </div>
          <div className="hud-card feature-card">
            <h3>📊 Live System Telemetry</h3>
            <p>Real-time CPU, RAM, battery, and connectivity monitoring built right into your glassmorphic HUD.</p>
          </div>
          <div className="hud-card feature-card">
            <h3>🔐 Secure User Profiles</h3>
            <p>Bcrypt password hashing, JWT authentication, and personalized settings isolated per user.</p>
          </div>
        </div>
      </main>
    </div>
  );
}