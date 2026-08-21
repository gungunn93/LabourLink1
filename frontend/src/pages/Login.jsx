import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { messageOf } from "../services/api";

export default function Login() {
  const { login } = useAuth();
  const nav = useNavigate();
  const [f, setF] = useState({ email: "", password: "" });
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setErr("");
    setLoading(true);
    try {
      const user = await login(f.email, f.password);
      nav(user.role === "worker" ? "/worker/dashboard" : user.role === "employer" ? "/employer/dashboard" : "/admin/dashboard");
    } catch (error) {
      const extra = error.response?.data?.error;
      if (extra?.needs_otp) {
        setErr("Verify OTP first. Check the OTP inbox in development mode.");
        return;
      }
      setErr(messageOf(error, "Login failed"));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-page">
      <form className="card auth-card" onSubmit={submit}>
        <p className="eyebrow">WELCOME BACK</p>
        <h1>Sign in to LabourLink</h1>
        {err && <div className="error">{err}</div>}
        <label className="field"><span>Email</span><input type="email" value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} required /></label>
        <label className="field"><span>Password</span><input type="password" value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} required /></label>
        <button className="btn primary" disabled={loading}>{loading ? "Signing in..." : "Login"}</button>
        <p>New here? <Link to="/register">Create an account</Link></p>
        <p className="muted">Demo: worker@labourlink.local / Worker@123</p>
      </form>
    </div>
  );
}
