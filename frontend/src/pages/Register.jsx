import React, { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import api, { messageOf } from "../services/api";

export default function Register() {
  const [params] = useSearchParams();
  const nav = useNavigate();
  const [cfg, setCfg] = useState({});
  const [f, setF] = useState({
    name: "", email: "", password: "", phone: "",
    role: params.get("role") === "employer" ? "employer" : "worker",
    skills: "", experience: 0, location: "",
  });
  const [id, setId] = useState(null);
  const [otp, setOtp] = useState("");
  const [err, setErr] = useState("");
  const [msg, setMsg] = useState("");
  const [wait, setWait] = useState(0);
  const up = (e) => setF({ ...f, [e.target.name]: e.target.value });

  useEffect(() => {
    api.get("/auth/otp-config").then((r) => setCfg(r.data.data || {})).catch(() => {});
  }, []);
  useEffect(() => {
    if (!wait) return;
    const t = setInterval(() => setWait((w) => Math.max(0, w - 1)), 1000);
    return () => clearInterval(t);
  }, [wait]);

  const reg = async (e) => {
    e.preventDefault();
    setErr("");
    try {
      const r = await api.post("/auth/register", f);
      setId(r.data.data.user_id);
      setWait(60);
      setMsg(r.data.message);
    } catch (error) {
      setErr(messageOf(error, "Registration failed"));
    }
  };

  const verify = async () => {
    setErr("");
    try {
      await api.post("/auth/verify-otp", { user_id: id, otp });
      setMsg("Mobile verified. You can log in now.");
      setTimeout(() => nav("/login"), 600);
    } catch (error) {
      setErr(messageOf(error, "Invalid OTP"));
    }
  };

  const resend = async () => {
    try {
      await api.post("/auth/resend-otp", { user_id: id });
      setWait(60);
      setMsg("A new OTP was sent.");
    } catch (error) {
      setErr(messageOf(error, "Could not resend OTP"));
    }
  };

  return (
    <div className="auth-page">
      <form className="card auth-card" onSubmit={reg}>
        <p className="eyebrow">CREATE ACCOUNT</p>
        <h1>Join LabourLink</h1>
        {err && <div className="error">{err}</div>}
        {msg && <div className="success">{msg}</div>}
        {!id ? (
          <>
            <input name="name" placeholder="Full name" onChange={up} required />
            <input name="email" type="email" placeholder="Email" onChange={up} required />
            <input name="phone" placeholder="10-digit mobile" onChange={up} required />
            <input name="password" type="password" placeholder="Password (min 8 characters)" onChange={up} required minLength={8} />
            <select name="role" value={f.role} onChange={up}>
              <option value="worker">Worker</option>
              <option value="employer">Employer</option>
            </select>
            {f.role === "worker" && (
              <>
                <input name="skills" placeholder="Skills (comma separated)" onChange={up} />
                <input name="experience" type="number" placeholder="Years of experience" onChange={up} />
              </>
            )}
            <input name="location" placeholder="City / area" onChange={up} />
            <button className="btn primary">Register & send OTP</button>
          </>
        ) : (
          <>
            <p>Enter the 6-digit OTP sent to {f.phone}.</p>
            {cfg.inbox_available && <p><Link to="/dev/otp-inbox">Open development OTP inbox</Link></p>}
            <input value={otp} onChange={(e) => setOtp(e.target.value)} placeholder="OTP" maxLength={6} />
            <button type="button" className="btn primary" onClick={verify}>Verify OTP</button>
            <button type="button" className="btn ghost" disabled={wait > 0} onClick={resend}>
              {wait > 0 ? `Resend in ${wait}s` : "Resend OTP"}
            </button>
          </>
        )}
        <p>Already registered? <Link to="/login">Login</Link></p>
      </form>
    </div>
  );
}
