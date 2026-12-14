import { createContext, useCallback, useContext, useEffect, useState } from "react";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";
const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => localStorage.getItem("jarvis_token"));
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(Boolean(localStorage.getItem("jarvis_token")));

  const fetchProfile = useCallback(async (activeToken, signal) => {
    if (!activeToken) {
      setUser(null);
      setLoading(false);
      return;
    }

    try {
      const res = await fetch(`${API_BASE}/api/auth/me`, {
        headers: { Authorization: `Bearer ${activeToken}` },
        signal,
      });

      if (res.status === 401 || res.status === 403) {
        localStorage.removeItem("jarvis_token");
        setToken(null);
        setUser(null);
        return;
      }

      if (!res.ok) throw new Error("Failed to verify session");
      const data = await res.json();
      setUser(data.user ?? data);
    } catch (err) {
      if (err.name === "AbortError") return;
      console.error("[AUTH] Profile verification error:", err);
    } finally {
      if (!signal?.aborted) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    if (token) {
      setLoading(true);
    }
    fetchProfile(token, controller.signal);
    return () => controller.abort();
  }, [token, fetchProfile]);

  const saveSession = (accessToken, userData) => {
    localStorage.setItem("jarvis_token", accessToken);
    setToken(accessToken);
    setUser(userData);
    setLoading(false);
  };

  const refreshProfile = useCallback(() => {
    if (!token) return Promise.resolve();
    return fetchProfile(token);
  }, [token, fetchProfile]);

  const logout = () => {
    localStorage.removeItem("jarvis_token");
    setToken(null);
    setUser(null);
    setLoading(false);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        isAuthenticated: Boolean(token && user),
        saveSession,
        refreshProfile,
        setUser,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside an AuthProvider");
  }
  return ctx;
}