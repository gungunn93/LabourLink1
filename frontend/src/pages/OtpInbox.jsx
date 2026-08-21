import React, { useEffect, useState } from "react";
import api from "../services/api";
import { ErrorBox } from "../components/States";

export default function OtpInbox() {
  const [items, setItems] = useState([]);
  const [err, setErr] = useState("");
  const load = () => {
    api.get("/auth/dev/otp-inbox").then((r) => setItems(r.data.data || [])).catch((e) => setErr(e.response?.data?.message || "Inbox unavailable"));
  };
  useEffect(load, []);
  return (
    <div className="page">
      <h1>Development OTP inbox</h1>
      <p>This page only works when APP_ENV=development and OTP_PROVIDER=dev. Production SMS uses Twilio or MSG91.</p>
      <ErrorBox text={err} />
      <div className="grid">
        {items.map((x) => (
          <div className="card" key={x.id}>
            <p><b>{x.phone}</b> · {x.email}</p>
            <p className="price">{x.otp}</p>
            <p>{x.purpose} · {x.consumed ? "used" : "active"} · {x.created_at}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
