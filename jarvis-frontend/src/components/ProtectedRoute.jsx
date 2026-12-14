import { Navigate, useLocation } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function ProtectedRoute({ children }) {
  const { isAuthenticated, loading } = useAuth();
  const location = useLocation();

  if (loading) {
    return (
      <div className="auth-shell" role="status" aria-live="polite">
        <div className="hud-card auth-card" style={{ textAlign: "center" }}>
          <p style={{ color: "#7dd3fc", letterSpacing: "0.1em" }}>
            VERIFYING CREDENTIALS...
          </p>
        </div>
      </div>
    );
  }

  return isAuthenticated ? (
    children
  ) : (
    <Navigate to="/login" state={{ from: location }} replace />
  );
}