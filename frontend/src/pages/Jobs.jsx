import React, { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import api, { messageOf } from "../services/api";
import { Badge, Empty, ErrorBox, Loading } from "../components/States";

export default function Jobs() {
  const [jobs, setJobs] = useState([]);
  const [cats, setCats] = useState([]);
  const [q, setQ] = useState("");
  const [category, setCategory] = useState("");
  const [sort, setSort] = useState("newest");
  const [err, setErr] = useState("");
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setErr("");
    setLoading(true);
    try {
      const r = await api.get("/jobs", { params: { q, category, sort } });
      setJobs(r.data.data || []);
    } catch (e) {
      setErr(messageOf(e, "Unable to load jobs"));
    } finally {
      setLoading(false);
    }
  };
  useEffect(() => { api.get("/categories").then((r) => setCats(r.data.data || [])).catch(() => {}); load(); }, []);

  return (
    <div className="page">
      <p className="crumbs">Home / Jobs</p>
      <h1>Find nearby work</h1>
      <div className="search-row">
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search title, skill or area" />
        <select value={category} onChange={(e) => setCategory(e.target.value)}>
          <option value="">All categories</option>
          {cats.map((c) => <option key={c.id} value={c.name}>{c.name}</option>)}
        </select>
        <select value={sort} onChange={(e) => setSort(e.target.value)}>
          <option value="newest">Newest</option>
          <option value="wage">Highest wage</option>
          <option value="nearest">Nearest</option>
        </select>
        <button className="btn primary" onClick={load}>Search</button>
      </div>
      <ErrorBox text={err} />
      {loading ? <Loading text="Loading jobs..." /> : jobs.length === 0 ? (
        <Empty title="No jobs available in your area right now." text="Try another category or check back later." />
      ) : (
        <div className="grid cols-3">
          {jobs.map((j) => (
            <div className="card" key={j.id}>
              <Badge>{j.status}</Badge>
              <h2>{j.title}</h2>
              <p>{j.location}</p>
              <p>{j.category} · {j.required_skills || "General"}</p>
              <p className="price">₹{j.wage}</p>
              {j.distance_km != null && <p>{j.distance_km} km away</p>}
              <Link className="btn ghost" to={"/jobs/" + j.id}>View details</Link>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
