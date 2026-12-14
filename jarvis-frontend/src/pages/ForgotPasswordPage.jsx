import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import "./AuthPages.css";

const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export default function ForgotPasswordPage() {
  const [step, setStep] = useState(1); // 1 = request OTP, 2 = verify OTP & reset
  const [email, setEmail] = useState("");
  const [otp, setOtp] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const navigate = useNavigate();

  const handleRequestOtp = async (e) => {
    e.preventDefault();
    setError("");
    setMessage("");
    setSubmitting(true);

    try {
      const cleanEmail = email.trim();
      const res = await fetch(`${API_BASE}/api/auth/forgot-password`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email: cleanEmail }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to send OTP");

      setEmail(cleanEmail);
      setMessage(
        data.message || "A 6-digit OTP has been sent to your registered email."
      );
      setStep(2);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleResetPassword = async (e) => {
    e.preventDefault();
    setError("");
    setMessage("");
    setSubmitting(true);

    try {
      const res = await fetch(`${API_BASE}/api/auth/reset-password`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: email.trim(),
          otp: otp.trim(),
          new_password: newPassword,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Reset failed");

      setMessage("Password updated! Redirecting to login...");
      setTimeout(() => navigate("/login"), 1500);
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleChangeEmail = (e) => {
    e.preventDefault();
    setError("");
    setMessage("");
    setOtp("");
    setStep(1);
  };

  return (
    <div className="auth-shell">
      <div className="hud-card auth-card">
        <div className="auth-header">
          <div className="mini-reactor">
            <div className="mini-reactor-tri" />
          </div>
          <h2>Reset Password</h2>
          <p>
            {step === 1
              ? "Enter your email to receive a 6-digit recovery OTP"
              : "Enter the 6-digit OTP sent to your email and choose a new password"}
          </p>
        </div>

        {error && <div className="auth-alert error">{error}</div>}
        {message && <div className="auth-alert success">{message}</div>}

        {step === 1 ? (
          <form className="auth-form" onSubmit={handleRequestOtp}>
            <div className="form-group">
              <label>Registered Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
              />
            </div>
            <button className="btn-primary" type="submit" disabled={submitting}>
              {submitting ? "Sending OTP..." : "Send 6-Digit OTP"}
            </button>
          </form>
        ) : (
          <form className="auth-form" onSubmit={handleResetPassword}>
            <div className="form-group">
              <label>6-Digit OTP</label>
              <input
                type="text"
                inputMode="numeric"
                pattern="\d{6}"
                required
                maxLength={6}
                minLength={6}
                value={otp}
                onChange={(e) => setOtp(e.target.value.replace(/\D/g, ""))}
                placeholder="e.g., 482910"
              />
            </div>

            <div className="form-group">
              <label>New Password</label>
              <input
                type="password"
                required
                minLength={6}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="Minimum 6 characters"
              />
            </div>

            <button className="btn-primary" type="submit" disabled={submitting}>
              {submitting ? "Resetting..." : "Update Password"}
            </button>
          </form>
        )}

        <div className="auth-links">
          <Link to="/login">← Back to Login</Link>
          {step === 2 && (
            <a href="#resend" onClick={handleChangeEmail}>
              Change Email
            </a>
          )}
        </div>
      </div>
    </div>
  );
}