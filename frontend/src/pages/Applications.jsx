import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import api, { messageOf } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { Badge, Empty, ErrorBox, Loading } from "../components/States";
import { useToast } from "../context/ToastContext";
import ProfileModal from "../components/ProfileModal";

export default function Applications() {
  const { user } = useAuth();
  const toast = useToast();
  const nav = useNavigate();
  const [items, setItems] = useState([]);
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(true);
  const [modal, setModal] = useState({ open: false, role: "worker", userId: null });
  const load = () => api.get("/applications").then((r) => setItems(r.data.data || [])).catch((e) => setErr(messageOf(e))).finally(() => setLoading(false));
  useEffect(() => { load(); }, []);

  const update = async (id, status) => {
    try { await api.put("/applications/" + id + "/status", { status }); toast.success("Updated"); load(); }
    catch (e) { setErr(messageOf(e)); }
  };
  const chat = async (a) => {
    try {
      await api.post("/conversations", { job_id: a.job.id, worker_id: a.worker.id, employer_id: a.job.employer_id });
      nav("/messages");
    } catch (e) { setErr(messageOf(e)); }
  };
  const openWorker = (id) => setModal({ open: true, role: "worker", userId: id });
  const openEmployer = (id) => setModal({ open: true, role: "employer", userId: id });

  if (loading) return <div className="page"><Loading /></div>;
  return (
    <div className="page">
      <h1>Applications</h1>
      <ErrorBox text={err} />
      {items.length === 0 ? <Empty title="No applications yet." text="Workers appear here after they apply." /> : (
        <div className="grid">{items.map((a) => (
          <div className="card" key={a.id}>
            <Badge>{a.status}</Badge>
            <h3>{a.job?.title}</h3>
            {a.worker && (
              <p>Worker: <button className="link-btn" data-testid={`worker-name-${a.worker.id}`} onClick={() => openWorker(a.worker.id)}>{a.worker.name}</button> · {a.worker.phone}</p>
            )}
            {user?.role === "worker" && a.job?.employer_id && (
              <p>Employer: <button className="link-btn" data-testid={`employer-name-${a.job.employer_id}`} onClick={() => openEmployer(a.job.employer_id)}>View employer</button></p>
            )}
            <p>Agreed wage: ₹{a.agreed_wage || a.job?.wage}</p>
            <div className="actions">
              <Link className="btn ghost" to={"/jobs/" + a.job.id}>Job</Link>
              <button className="btn ghost" onClick={() => chat(a)}>Chat</button>
              <button className="btn ghost" onClick={() => nav(`/negotiation?job=${a.job.id}&worker=${a.worker?.id}`)}>Negotiate</button>
              {user?.role === "employer" && a.status === "Pending" && (
                <>
                  <button className="btn primary" onClick={() => update(a.id, "Accepted")}>Accept</button>
                  <button className="btn danger" onClick={() => update(a.id, "Rejected")}>Reject</button>
                </>
              )}
              {user?.role === "employer" && ["Accepted","Assigned"].includes(a.status) && (
                <button className="btn secondary" onClick={() => update(a.id, "Ongoing")}>Mark ongoing</button>
              )}
            </div>
          </div>
        ))}</div>
      )}
      <ProfileModal open={modal.open} role={modal.role} userId={modal.userId} onClose={() => setModal({ ...modal, open: false })} />
    </div>
  );
}
