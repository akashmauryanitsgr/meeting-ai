"use client";

/**
 * history/page.tsx — Meeting History
 * ====================================
 * Lists all past meetings from the backend.
 * Supports search/filter and links to full meeting view.
 */

import { useState, useEffect } from "react";
import { getMeetings, type MeetingListItem } from "../../lib/api";
import Link from "next/link";

function formatDuration(seconds: number) {
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}m ${s}s`;
}

export default function HistoryPage() {
  const [meetings, setMeetings] = useState<MeetingListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");

  useEffect(() => {
    getMeetings()
      .then(setMeetings)
      .catch(() => setMeetings([]))
      .finally(() => setLoading(false));
  }, []);

  const filtered = meetings.filter(
    (m) =>
      m.title.toLowerCase().includes(search.toLowerCase()) ||
      m.summary.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="animate-fade-in">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="page-title">Meeting History</h1>
          <p className="page-sub">{meetings.length} meetings analyzed</p>
        </div>
        <Link href="/dashboard" className="btn-primary text-xs">
          + New Meeting
        </Link>
      </div>

      <input
        className="input-field mb-6"
        placeholder="🔍  Search meetings..."
        value={search}
        onChange={(e) => setSearch(e.target.value)}
      />

      {loading && (
        <div className="text-sm text-center py-12" style={{ color: "rgba(240,240,255,0.3)" }}>
          Loading meetings...
        </div>
      )}

      {!loading && filtered.length === 0 && (
        <div
          className="card text-center py-16"
          style={{ color: "rgba(240,240,255,0.3)" }}
        >
          <div className="text-4xl mb-4">🎙</div>
          <p className="text-sm">
            {search ? "No meetings match your search." : "No meetings yet. Upload your first meeting!"}
          </p>
          {!search && (
            <Link href="/dashboard" className="btn-primary text-xs mt-4 inline-flex">
              Upload Meeting
            </Link>
          )}
        </div>
      )}

      {filtered.map((m) => (
        <div
          key={m.meeting_id}
          className="p-5 rounded-2xl border mb-3 cursor-pointer transition-all duration-200"
          style={{
            background: "linear-gradient(135deg, rgba(26,31,110,0.35), rgba(13,17,71,0.55))",
            borderColor: "rgba(139,60,247,0.2)",
          }}
          onMouseEnter={(e) => {
            (e.currentTarget as HTMLElement).style.borderColor = "rgba(232,40,74,0.4)";
            (e.currentTarget as HTMLElement).style.transform = "translateX(3px)";
          }}
          onMouseLeave={(e) => {
            (e.currentTarget as HTMLElement).style.borderColor = "rgba(139,60,247,0.2)";
            (e.currentTarget as HTMLElement).style.transform = "translateX(0)";
          }}
        >
          <div
            className="text-base font-bold mb-2"
            style={{ fontFamily: "'Syne', sans-serif" }}
          >
            {m.title}
          </div>
          <div className="flex gap-2 flex-wrap mb-3">
            <span className="chip chip-rose">
              📅 {new Date(m.created_at).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric" })}
            </span>
            {m.duration > 0 && (
              <span className="chip chip-violet">⏱ {formatDuration(m.duration)}</span>
            )}
            <span className="chip chip-blue">👥 {m.speaker_count} speakers</span>
            <span className="chip chip-green">✅ {m.task_count} tasks</span>
            <span className="chip" style={{ background: "rgba(139,60,247,0.15)", color: "#C4B5FD" }}>
              ⚡ {m.decision_count} decisions
            </span>
          </div>
          <p className="text-xs leading-relaxed mb-3" style={{ color: "rgba(240,240,255,0.4)" }}>
            {m.summary}
          </p>
          <div className="flex justify-end">
            <Link
              href={`/dashboard?id=${m.meeting_id}`}
              className="btn-ghost text-xs"
            >
              Open Details →
            </Link>
          </div>
        </div>
      ))}
    </div>
  );
}
