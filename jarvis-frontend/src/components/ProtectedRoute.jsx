import { Navigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function ProtectedRoute({ children }) {
  const { isAuthenticated, loading } = useAuth();

  if (loading) {
    return (
      <div className="auth-shell">
        <div className="hud-card auth-card" style={{ textAlign: "center" }}>
          <p style={{ color: "#7dd3fc", letterSpacing: "0.1em" }}>
            VERIFYING CREDENTIALS...
          </p>
        </div>
      </div>
    );
  }

  return isAuthenticated ? children : <Navigate to="/login" replace />;
}