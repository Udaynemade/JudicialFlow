
import React, { useState } from "react";


const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export default function AuthPage({ onAuthenticated }) {
  const [mode, setMode] = useState("login");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState("lawyer");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function handleSubmit(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    setNotice("");

    const isSignup = mode === "signup";
    const endpoint = isSignup ? "/api/auth/register" : "/api/auth/login";

    const payload = isSignup
      ? { name: name.trim(), email: email.trim(), password, role }
      : { email: email.trim(), password };

    try {
      const response = await fetch(`${API}${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const data = await response.json().catch(() => ({}));

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Authentication failed. Please try again."
        );
      }

      if (!data.access_token || !data.user) {
        throw new Error("The server returned an incomplete login response.");
      }

      localStorage.setItem("judicialflow_token", data.access_token);
      localStorage.setItem("judicialflow_user", JSON.stringify(data.user));

      onAuthenticated(data.user, data.access_token);
    } catch (err) {
      setError(err.message || "Could not connect to the backend.");
    } finally {
      setLoading(false);
    }
  }

  function changeMode(nextMode) {
    setMode(nextMode);
    setError("");
    setNotice("");
  }

  return (
    <div style={styles.page}>
      <div style={styles.card}>
        <div style={styles.logo}>⚖</div>
        <p style={styles.eyebrow}>COURT CASE INTELLIGENCE</p>
        <h1 style={styles.title}>JudicialFlow</h1>
        <p style={styles.subtitle}>
          Transparent case prioritization and hearing schedule support.
        </p>

        <div style={styles.tabs}>
          <button
            type="button"
            onClick={() => changeMode("login")}
            style={mode === "login" ? styles.activeTab : styles.tab}
          >
            Login
          </button>
          <button
            type="button"
            onClick={() => changeMode("signup")}
            style={mode === "signup" ? styles.activeTab : styles.tab}
          >
            Sign up
          </button>
        </div>

        <h2 style={styles.heading}>
          {mode === "login" ? "Welcome back" : "Create your account"}
        </h2>
        <p style={styles.helper}>
          {mode === "login"
            ? "Enter your account details to continue."
            : "Register as Court Staff or Lawyer."}
        </p>

        {error && <div role="alert" style={styles.error}>{error}</div>}
        {notice && <div role="status" style={styles.notice}>{notice}</div>}

        <form onSubmit={handleSubmit} style={styles.form}>
          {mode === "signup" && (
            <>
              <label style={styles.label} htmlFor="auth-name">Full name</label>
              <input
                id="auth-name"
                style={styles.input}
                value={name}
                onChange={(e) => setName(e.target.value)}
                minLength={2}
                maxLength={80}
                autoComplete="name"
                required
                placeholder="Enter your full name"
              />

              <label style={styles.label} htmlFor="auth-role">Account role</label>
              <select
                id="auth-role"
                style={styles.input}
                value={role}
                onChange={(e) => setRole(e.target.value)}
              >
                <option value="lawyer">Lawyer</option>
                <option value="court_staff">Court Staff</option>
              </select>
            </>
          )}

          <label style={styles.label} htmlFor="auth-email">Email address</label>
          <input
            id="auth-email"
            type="email"
            style={styles.input}
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
            required
            placeholder="you@example.com"
          />

          <label style={styles.label} htmlFor="auth-password">Password</label>
          <input
            id="auth-password"
            type="password"
            style={styles.input}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete={mode === "login" ? "current-password" : "new-password"}
            minLength={mode === "signup" ? 8 : undefined}
            maxLength={72}
            required
            placeholder={mode === "signup" ? "At least 8 characters" : "Enter your password"}
          />

          <button type="submit" style={styles.submit} disabled={loading}>
            {loading
              ? "Please wait..."
              : mode === "login"
                ? "Login to JudicialFlow"
                : "Create account"}
          </button>
        </form>

        <p style={styles.footer}>
          Judge/Admin accounts must be provisioned by an authorized administrator.
        </p>
      </div>
    </div>
  );
}

const styles = {
  page: {
    minHeight: "100vh",
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    padding: 24,
    boxSizing: "border-box",
    background: "linear-gradient(135deg, #eef2ff 0%, #f8fafc 55%, #e0e7ff 100%)",
    fontFamily: "Inter, Segoe UI, Arial, sans-serif",
    color: "#17233b",
  },
  card: {
    width: "100%",
    maxWidth: 440,
    padding: "34px 32px",
    background: "#ffffff",
    border: "1px solid #e5eaf3",
    borderRadius: 20,
    boxShadow: "0 20px 60px rgba(35, 52, 90, 0.12)",
    boxSizing: "border-box",
  },
  logo: {
    width: 48,
    height: 48,
    display: "grid",
    placeItems: "center",
    background: "#263f88",
    color: "#fff",
    borderRadius: 14,
    fontSize: 27,
  },
  eyebrow: {
    margin: "22px 0 6px",
    color: "#586da9",
    fontSize: 11,
    fontWeight: 800,
    letterSpacing: 1.6,
  },
  title: { margin: 0, fontSize: 30, letterSpacing: -0.8 },
  subtitle: { color: "#718096", fontSize: 13, lineHeight: 1.6 },
  tabs: {
    display: "flex",
    padding: 4,
    margin: "24px 0",
    borderRadius: 10,
    background: "#f1f4fa",
    gap: 4,
  },
  tab: {
    flex: 1,
    padding: 11,
    border: 0,
    borderRadius: 8,
    background: "transparent",
    color: "#65718a",
    fontWeight: 700,
    cursor: "pointer",
  },
  activeTab: {
    flex: 1,
    padding: 11,
    border: 0,
    borderRadius: 8,
    background: "#fff",
    color: "#263f88",
    fontWeight: 800,
    boxShadow: "0 2px 8px rgba(20, 35, 70, 0.08)",
    cursor: "pointer",
  },
  heading: { margin: "0 0 6px", fontSize: 21 },
  helper: { margin: "0 0 20px", color: "#718096", fontSize: 13 },
  form: { display: "flex", flexDirection: "column", gap: 9 },
  label: { marginTop: 5, fontSize: 13, fontWeight: 700 },
  input: {
    width: "100%",
    padding: "12px 13px",
    border: "1px solid #dce3ef",
    borderRadius: 9,
    background: "#fff",
    fontSize: 14,
    boxSizing: "border-box",
    outlineColor: "#526fca",
  },
  submit: {
    marginTop: 12,
    padding: 13,
    border: 0,
    borderRadius: 9,
    background: "#293f88",
    color: "#fff",
    fontWeight: 800,
    fontSize: 14,
    cursor: "pointer",
  },
  error: {
    padding: 11,
    marginBottom: 12,
    borderRadius: 8,
    background: "#fff0f0",
    color: "#a61b1b",
    fontSize: 13,
  },
  notice: {
    padding: 11,
    marginBottom: 12,
    borderRadius: 8,
    background: "#effaf3",
    color: "#176b3a",
    fontSize: 13,
  },
  footer: {
    margin: "22px 0 0",
    color: "#8490a4",
    fontSize: 11,
    lineHeight: 1.6,
    textAlign: "center",
  },
};
