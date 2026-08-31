import React from "react";

function Stars({ value = 0 }) {
  const full = Math.round(value);
  return (
    <span className="stars" aria-label={`${value} out of 5`}>
      {[1, 2, 3, 4, 5].map((n) => (
        <span key={n} className={n <= full ? "star on" : "star"}>★</span>
      ))}
    </span>
  );
}

export function RatingBreakdown({ rating }) {
  if (!rating) return null;
  const total = rating.count || 0;
  return (
    <div className="rating-summary" data-testid="rating-summary">
      <div className="rating-score">
        <div className="rating-avg" data-testid="rating-avg">{Number(rating.average || 0).toFixed(1)}</div>
        <Stars value={rating.average || 0} />
        <div className="rating-count muted">{total} review{total === 1 ? "" : "s"}</div>
      </div>
      <div className="rating-bars">
        {(rating.breakdown || []).map((b) => {
          const pct = total ? Math.round((b.count / total) * 100) : 0;
          return (
            <div key={b.stars} className="rating-bar-row">
              <span className="rating-bar-label">{b.stars}★</span>
              <div className="rating-bar-track"><div className="rating-bar-fill" style={{ width: `${pct}%` }} /></div>
              <span className="rating-bar-count muted">{b.count}</span>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function ReviewList({ reviews }) {
  if (!reviews || reviews.length === 0) return <p className="muted" data-testid="no-reviews">No reviews yet.</p>;
  return (
    <ul className="review-list" data-testid="review-list">
      {reviews.map((r, i) => (
        <li key={`${r.date}-${i}`} className="review-item">
          <div className="review-head">
            <b>{r.reviewer}</b>
            <Stars value={r.rating} />
            {r.date && <span className="muted">· {new Date(r.date).toLocaleDateString()}</span>}
          </div>
          {r.comment && <p className="review-comment">{r.comment}</p>}
        </li>
      ))}
    </ul>
  );
}

export default function ProfileView({ role, data }) {
  if (!data) return null;
  const p = data.profile || {};
  const isWorker = role === "worker";
  return (
    <div className="profile-view" data-testid={`public-profile-${role}`}>
      <div className="profile-head">
        <div className="profile-avatar">{(data.user?.name || "?").slice(0, 1).toUpperCase()}</div>
        <div>
          <h2 data-testid="profile-name">{data.user?.name}</h2>
          <p className="muted">
            {isWorker
              ? `${p.skills || "Skilled worker"} · ${p.experience || 0} yrs exp · ${p.location || "Location unavailable"}`
              : `${p.company_name || "Employer"} · ${p.employer_type || ""} · ${p.location || ""}`}
          </p>
          <p className="muted">
            {isWorker
              ? `Availability: ${p.availability || "—"} · Completed jobs: ${p.completed_jobs || 0}`
              : `Jobs posted: ${p.jobs_posted || 0} · Workers hired: ${p.workers_hired || 0}`}
          </p>
        </div>
      </div>
      {!isWorker && p.about && <p className="profile-about">{p.about}</p>}
      {isWorker && p.languages && <p className="muted">Languages: {p.languages}</p>}
      <RatingBreakdown rating={data.rating} />
      <h3>Reviews</h3>
      <ReviewList reviews={data.reviews} />
    </div>
  );
}
