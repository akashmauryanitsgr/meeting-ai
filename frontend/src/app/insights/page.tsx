"use client";

/**
 * insights/page.tsx — Meeting Insights & Analytics
 * ==================================================
 * Visual analytics dashboard for a meeting.
 * Shows:
 * - Speaker time distribution bars
 * - Topic coverage breakdown
 * - Meeting health scores
 * - Stat summary cards
 *
 * Fetches real data from: GET /api/meetings/{id}/analytics
 * Falls back to demo data if no meeting ID in URL params.
 */

import { useState, useEffect } from "react";
import { getMeetingAnalytics, getMeeting, type Analytics, type Meeting } from "../../lib/api";
import Link from "next/link";

// ── Demo data shown when no real meeting is loaded ──────────────────────
const DEMO_MEETING: Partial<Meeting> = {
  meeting_id: "demo",
  title: "Q4 Product Roadmap Planning",
  duration: 3480,
  speaker_count: 4,
  tasks: [
    { task: "Draft Auth v2 spec", assignee: "Akash", due_date: "Mar 14", priority: "high" },
    { task: "Set up Chroma staging env", assignee: "Rahul", due_date: "Mar 12", priority: "high" },
    { task: "Design dashboard wireframes", assignee: "Priya", due_date: "Mar 18", priority: "medium" },
    { task: "Write API migration guide", assignee: "Dev", due_date: "Mar 21", priority: "low" },
  ],
  decisions: [
    "Adopt Gemini 1.5 Flash as primary LLM",
    "Use Chroma as vector database",
    "API v2 will maintain 6 months backwards compatibility",
    "Budget of ₹12K approved for Q4 contractors",
  ],
  topics: [
    { name: "Auth Overhaul", start_time: "00:04", duration_minutes: 14, summary: "OAuth vs JWT discussion" },
    { name: "Dashboard Analytics", start_time: "00:18", duration_minutes: 11, summary: "New metrics design" },
    { name: "API v2 Design", start_time: "00:29", duration_minutes: 18, summary: "Breaking changes plan" },
    { name: "Budget Discussion", start_time: "00:47", duration_minutes: 8, summary: "Q4 contractor budget" },
    { name: "Timeline & Milestones", start_time: "00:55", duration_minutes: 3, summary: "Deadline review" },
  ],
};

const DEMO_ANALYTICS: Analytics = {
  meeting_id: "demo",
  speaker_stats: [
    { name: "Akash", seconds: 1320, percentage: 38 },
    { name: "Rahul", seconds: 960, percentage: 27.6 },
    { name: "Priya", seconds: 780, percentage: 22.4 },
    { name: "Dev", seconds: 420, percentage: 12 },
  ],
  most_active_speaker: "Akash",
  topic_count: 5,
  task_count: 4,
  decision_count: 4,
};

const SPEAKER_COLORS = ["#E8284A", "#8B3CF7", "#FF3C7E", "#3B82F6", "#F472A0"];
const TOPIC_COLORS = ["#E8284A", "#8B3CF7", "#FF3C7E", "#3B82F6", "#F472A0"];

function formatDuration(seconds: number) {
  const m = Math.floor(seconds / 60);
  return `${m}m`;
}

export default function InsightsPage() {
  const [analytics, setAnalytics] = useState<Analytics>(DEMO_ANALYTICS);
  const [meeting, setMeeting] = useState<Partial<Meeting>>(DEMO_MEETING);
  const [loading, setLoading] = useState(false);
  const [isDemo, setIsDemo] = useState(true);

  // Try to load real meeting from URL param ?id=
  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const id = params.get("id");
    if (!id) return;

    setLoading(true);
    setIsDemo(false);
    Promise.all([getMeetingAnalytics(id), getMeeting(id)])
      .then(([analyticsData, meetingData]) => {
        setAnalytics(analyticsData);
        setMeeting(meetingData);
      })
      .catch(() => {
        setIsDemo(true);
        setAnalytics(DEMO_ANALYTICS);
        setMeeting(DEMO_MEETING);
      })
      .finally(() => setLoading(false));
  }, []);

  const totalTopicMinutes = (meeting.topics || []).reduce((a, t) => a + t.duration_minutes, 0) || 1;

  const healthScores = [
    {
      label: "Participation Balance",
      icon: "👥",
      score: Math.round(
        100 - (analytics.speaker_stats[0]?.percentage ?? 50) + 50
      ),
      note: "Good spread",
    },
    {
      label: "Decision Clarity",
      icon: "⚡",
      score: Math.min(100, (analytics.decision_count || 0) * 22 + 10),
      note: "Clear outcomes",
    },
    {
      label: "Action Coverage",
      icon: "✅",
      score: Math.min(100, (analytics.task_count || 0) * 20 + 5),
      note: "Well assigned",
    },
  ];

  return (
    <div style={{ animation: "fadeIn 0.4s ease" }}>

      {/* ── Header ─────────────────────────────────────────────── */}
      <div className="flex items-start justify-between mb-8">
        <div>
          <h1 className="page-title">Meeting Insights</h1>
          <p className="page-sub">
            {meeting.title}
            {isDemo && (
              <span
                className="ml-2 chip chip-violet"
                style={{ fontSize: 10, verticalAlign: "middle" }}
              >
                Demo Data
              </span>
            )}
          </p>
        </div>
        <div className="flex gap-2">
          <Link href="/history" className="btn-ghost text-xs">
            ← History
          </Link>
          <Link href="/dashboard" className="btn-primary text-xs">
            + New Meeting
          </Link>
        </div>
      </div>

      {loading && (
        <p className="text-sm mb-6" style={{ color: "rgba(240,240,255,0.35)" }}>
          Loading analytics...
        </p>
      )}

      {/* ── STAT CARDS ─────────────────────────────────────────── */}
      <div
        style={{ display: "grid", gridTemplateColumns: "repeat(4,1fr)", gap: 16, marginBottom: 24 }}
      >
        {[
          {
            label: "Duration",
            value: meeting.duration ? formatDuration(meeting.duration) : "—",
            icon: "⏱",
            cls: "#E8284A",
          },
          {
            label: "Speakers",
            value: analytics.speaker_stats.length || meeting.speaker_count || 0,
            icon: "👥",
            cls: "#8B3CF7",
          },
          {
            label: "Action Items",
            value: analytics.task_count,
            icon: "✅",
            cls: "#FF3C7E",
          },
          {
            label: "Decisions",
            value: analytics.decision_count,
            icon: "⚡",
            cls: "#3B82F6",
          },
        ].map((s, i) => (
          <div
            key={i}
            className="card"
            style={{ padding: "20px", position: "relative", overflow: "hidden" }}
          >
            <div
              style={{
                position: "absolute",
                top: "-30%",
                right: "-20%",
                width: 80,
                height: 80,
                borderRadius: "50%",
                background: s.cls,
                opacity: 0.1,
              }}
            />
            <div style={{ fontSize: 22, marginBottom: 10 }}>{s.icon}</div>
            <div
              style={{
                fontFamily: "'Clash Display', sans-serif",
                fontSize: 32,
                fontWeight: 700,
                background: "linear-gradient(135deg, #F0F0FF, #F472A0)",
                WebkitBackgroundClip: "text",
                WebkitTextFillColor: "transparent",
                backgroundClip: "text",
                lineHeight: 1,
              }}
            >
              {s.value}
            </div>
            <div style={{ fontSize: 12, color: "rgba(240,240,255,0.4)", marginTop: 6 }}>
              {s.label}
            </div>
          </div>
        ))}
      </div>

      {/* ── SPEAKER + TOPICS ROW ───────────────────────────────── */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20, marginBottom: 20 }}>

        {/* Speaker Distribution */}
        <div className="card">
          <div className="card-title">🎙 Speaking Time Distribution</div>
          {analytics.speaker_stats.map((s, i) => (
            <div key={i} style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 14 }}>
              <div
                style={{
                  fontSize: 13,
                  fontWeight: 600,
                  width: 56,
                  flexShrink: 0,
                  color: SPEAKER_COLORS[i % SPEAKER_COLORS.length],
                }}
              >
                {s.name}
              </div>
              <div
                style={{
                  flex: 1,
                  background: "rgba(255,255,255,0.05)",
                  borderRadius: 4,
                  height: 26,
                  overflow: "hidden",
                }}
              >
                <div
                  style={{
                    width: `${s.percentage}%`,
                    height: "100%",
                    background: `linear-gradient(90deg, ${SPEAKER_COLORS[i % SPEAKER_COLORS.length]}CC, ${SPEAKER_COLORS[i % SPEAKER_COLORS.length]}55)`,
                    borderRadius: 4,
                    display: "flex",
                    alignItems: "center",
                    paddingLeft: 10,
                    fontSize: 12,
                    fontWeight: 700,
                    color: "white",
                    transition: "width 1.2s cubic-bezier(0.4,0,0.2,1)",
                  }}
                >
                  {s.percentage.toFixed(0)}%
                </div>
              </div>
              <div
                style={{ fontSize: 12, color: "rgba(240,240,255,0.4)", width: 42, textAlign: "right", flexShrink: 0 }}
              >
                {formatDuration(s.seconds)}
              </div>
            </div>
          ))}

          {/* Most active */}
          <div
            style={{
              marginTop: 16,
              padding: "14px 16px",
              background: "rgba(232,40,74,0.08)",
              borderRadius: 10,
              border: "1px solid rgba(232,40,74,0.2)",
            }}
          >
            <div style={{ fontSize: 11, color: "rgba(240,240,255,0.4)", marginBottom: 4 }}>
              Most Active Speaker
            </div>
            <div
              style={{
                fontFamily: "'Syne', sans-serif",
                fontSize: 20,
                fontWeight: 800,
                color: "#FF3C7E",
              }}
            >
              🏆 {analytics.most_active_speaker}
            </div>
            <div style={{ fontSize: 12, color: "rgba(240,240,255,0.4)", marginTop: 2 }}>
              {analytics.speaker_stats[0]?.percentage.toFixed(0)}% of meeting ·{" "}
              {formatDuration(analytics.speaker_stats[0]?.seconds ?? 0)} total
            </div>
          </div>
        </div>

        {/* Topic Coverage */}
        <div className="card">
          <div className="card-title">📊 Topic Coverage</div>
          {(meeting.topics || []).map((t, i) => {
            const pct = Math.round((t.duration_minutes / totalTopicMinutes) * 100);
            return (
              <div key={i} style={{ marginBottom: 14 }}>
                <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 5 }}>
                  <span style={{ fontSize: 13, color: "rgba(240,240,255,0.85)" }}>{t.name}</span>
                  <span style={{ fontSize: 11, color: "rgba(240,240,255,0.4)" }}>
                    {t.duration_minutes}m · {pct}%
                  </span>
                </div>
                <div className="progress-bar" style={{ height: 8 }}>
                  <div
                    className="progress-fill"
                    style={{
                      width: `${pct}%`,
                      background: `linear-gradient(90deg, ${TOPIC_COLORS[i % TOPIC_COLORS.length]}, ${TOPIC_COLORS[(i + 1) % TOPIC_COLORS.length]})`,
                    }}
                  />
                </div>
                <div style={{ fontSize: 11, color: "rgba(240,240,255,0.3)", marginTop: 3 }}>
                  {t.summary}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* ── HEALTH SCORES ──────────────────────────────────────── */}
      <div className="card mb-6">
        <div className="card-title">📈 Meeting Health Score</div>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(3,1fr)", gap: 0 }}>
          {healthScores.map((h, i) => (
            <div
              key={i}
              style={{
                textAlign: "center",
                padding: "20px 16px",
                borderRight: i < 2 ? "1px solid rgba(139,60,247,0.15)" : "none",
              }}
            >
              <div style={{ fontSize: 28, marginBottom: 8 }}>{h.icon}</div>
              <div
                style={{
                  fontFamily: "'Clash Display', sans-serif",
                  fontSize: 42,
                  fontWeight: 700,
                  background: "linear-gradient(135deg, #FF3C7E, #8B3CF7)",
                  WebkitBackgroundClip: "text",
                  WebkitTextFillColor: "transparent",
                  backgroundClip: "text",
                  lineHeight: 1,
                }}
              >
                {Math.min(99, h.score)}
              </div>
              <div style={{ fontSize: 12, color: "rgba(240,240,255,0.5)", marginTop: 6 }}>
                {h.label}
              </div>
              <div style={{ fontSize: 11, color: "#4ADE80", marginTop: 3 }}>{h.note}</div>
            </div>
          ))}
        </div>
      </div>

      {/* ── DECISIONS + TASKS SUMMARY ──────────────────────────── */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>

        {/* Decisions */}
        <div className="card">
          <div className="card-title">⚡ Key Decisions ({(meeting.decisions || []).length})</div>
          {(meeting.decisions || []).map((d, i) => (
            <div
              key={i}
              style={{
                display: "flex",
                gap: 12,
                padding: "10px 12px",
                background: "rgba(139,60,247,0.08)",
                borderRadius: 10,
                borderLeft: "3px solid #8B3CF7",
                marginBottom: 8,
              }}
            >
              <span style={{ flexShrink: 0 }}>⚡</span>
              <p style={{ fontSize: 13, color: "rgba(240,240,255,0.85)", lineHeight: 1.5 }}>{d}</p>
            </div>
          ))}
        </div>

        {/* Tasks summary */}
        <div className="card">
          <div className="card-title">✅ Action Items ({(meeting.tasks || []).length})</div>
          {(meeting.tasks || []).map((t, i) => (
            <div
              key={i}
              style={{
                display: "flex",
                alignItems: "flex-start",
                gap: 10,
                padding: "10px 12px",
                background: "rgba(26,31,110,0.3)",
                borderRadius: 10,
                border: "1px solid rgba(139,60,247,0.1)",
                marginBottom: 8,
              }}
            >
              <div
                style={{
                  width: 8,
                  height: 8,
                  borderRadius: "50%",
                  background: t.priority === "high" ? "#E8284A" : t.priority === "medium" ? "#F472A0" : "#3B82F6",
                  marginTop: 5,
                  flexShrink: 0,
                }}
              />
              <div style={{ flex: 1 }}>
                <p style={{ fontSize: 13, color: "rgba(240,240,255,0.85)", lineHeight: 1.4 }}>
                  {t.task}
                </p>
                <div style={{ display: "flex", gap: 6, marginTop: 4 }}>
                  <span className="chip chip-violet" style={{ fontSize: 10 }}>👤 {t.assignee}</span>
                  <span className="chip chip-blue" style={{ fontSize: 10 }}>📅 {t.due_date}</span>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}