"use client";

import { useEffect, useState } from "react";

interface Incident {
  id: string;
  incident_code: string;
  class_name: string;
  title: string;
  description?: string;
  latitude: number;
  longitude: number;
  location_accuracy_m?: number;
  status: string;
  created_at: string;
}

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8080/api/v1";

export default function DashboardPage() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [classFilter, setClassFilter] = useState("");
  const [apiNotice, setApiNotice] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  async function loadIncidents() {
    setLoading(true);
    setApiNotice(null);
    const params = new URLSearchParams();
    if (statusFilter) params.set("status", statusFilter);
    if (classFilter) params.set("class", classFilter);

    try {
      const res = await fetch(`${API_BASE}/incidents?${params.toString()}`);
      if (!res.ok) throw new Error(`API returned ${res.status}`);
      const data = await res.json();
      setIncidents(data.items || []);
    } catch {
      setApiNotice(
        `Core API (${API_BASE}) is offline. Start PostgreSQL/PostGIS and core-api via infra/docker/docker-compose.yml to load live incidents.`
      );
      setIncidents([]);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadIncidents();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [statusFilter, classFilter]);

  async function transition(id: string, toStatus: string, reason: string) {
    try {
      const res = await fetch(`${API_BASE}/incidents/${id}/transitions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ toStatus, reason }),
      });
      if (!res.ok) {
        const err = await res.json();
        setApiNotice(err?.error?.message || "Transition failed");
        return;
      }
      await loadIncidents();
    } catch {
      setApiNotice("Unable to reach Core API for status transition.");
    }
  }

  return (
    <>
      <header>
        <div>
          <h1>NAGAR-X Operations &amp; Reviewer Dashboard</h1>
          <div className="tagline">
            See Problems. Understand Them. Resolve Them. — Human-in-the-Loop Incident Workflow
          </div>
        </div>
        <button onClick={loadIncidents}>Refresh</button>
      </header>

      <main>
        <div className="controls">
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All Statuses</option>
            <option value="reported">Reported</option>
            <option value="verified">Verified</option>
            <option value="assigned">Assigned</option>
            <option value="in_progress">In Progress</option>
            <option value="repaired_pending_verification">Repaired (Pending Verification)</option>
            <option value="resolved">Resolved</option>
            <option value="rejected">Rejected</option>
          </select>

          <select value={classFilter} onChange={(e) => setClassFilter(e.target.value)}>
            <option value="">All Damage Classes</option>
            <option value="pothole">Pothole</option>
            <option value="longitudinal_crack">Longitudinal Crack</option>
            <option value="transverse_crack">Transverse Crack</option>
            <option value="alligator_cracking">Alligator Cracking</option>
          </select>
        </div>

        {apiNotice && <div className="banner">{apiNotice}</div>}

        {loading ? (
          <p className="meta">Loading incidents...</p>
        ) : incidents.length === 0 ? (
          <p className="meta">No incidents match the current filter.</p>
        ) : (
          <div className="grid">
            {incidents.map((inc) => (
              <article key={inc.id} className="card">
                <div className="card-head">
                  <strong>{inc.incident_code}</strong>
                  <span className={`badge ${inc.class_name}`}>{inc.class_name}</span>
                </div>
                <div>{inc.title}</div>
                <div className="meta">
                  <div>Status: <strong>{inc.status}</strong></div>
                  <div>
                    Location: {inc.latitude.toFixed(6)}, {inc.longitude.toFixed(6)}
                    {inc.location_accuracy_m != null
                      ? ` (±${inc.location_accuracy_m}m)`
                      : " (accuracy unknown)"}
                  </div>
                  <div>
                    <a
                      href={`https://www.openstreetmap.org/?mlat=${inc.latitude}&mlon=${inc.longitude}#map=17/${inc.latitude}/${inc.longitude}`}
                      target="_blank"
                      rel="noreferrer"
                      style={{ color: "#60a5fa" }}
                    >
                      View on OpenStreetMap
                    </a>
                  </div>
                </div>
                <div className="actions">
                  {inc.status === "reported" && (
                    <>
                      <button
                        className="primary"
                        onClick={() => transition(inc.id, "verified", "Confirmed by reviewer")}
                      >
                        Verify
                      </button>
                      <button
                        className="danger"
                        onClick={() => transition(inc.id, "rejected", "False positive rejected")}
                      >
                        Reject
                      </button>
                    </>
                  )}
                  {inc.status === "verified" && (
                    <button
                      className="primary"
                      onClick={() => transition(inc.id, "assigned", "Assigned to maintenance team")}
                    >
                      Assign
                    </button>
                  )}
                  {inc.status === "assigned" && (
                    <button
                      className="primary"
                      onClick={() => transition(inc.id, "in_progress", "Repair work started")}
                    >
                      Start Repair
                    </button>
                  )}
                </div>
              </article>
            ))}
          </div>
        )}
      </main>
    </>
  );
}
