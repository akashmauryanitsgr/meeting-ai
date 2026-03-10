"use client";

/**
 * minutes/page.tsx — Meeting Minutes Viewer
 * ===========================================
 * Displays auto-generated formal meeting minutes.
 * Supports viewing markdown, copying, and export.
 *
 * Fetches from: GET /api/meetings/{id}  →  meeting.minutes.markdown
 * Falls back to demo data if no meeting selected.
 */

import { useState, useEffect } from "react";
import { getMeeting, type Meeting } from "../../lib/api";
import Link from "next/link";

// ── Demo minutes data ──────────────────────────────────────────────────
const DEMO_MEETING = {
  meeting_id: "demo",
  title: "Q4 Product Roadmap Planning",
  created_at: new Date().toISOString(),
  duration: 3480,
  speaker_count: 4,
  summary:
    "Team aligned on three major Q4 features: Auth v2, analytics dashboard, and API v2 rollout. Budget of ₹12K approved for contractor support. All action items assigned with due dates.",
  decisions: [
    "Adopt Gemini 1.5 Flash as primary LLM for meeting analysis",
    "Use Chroma as the vector database solution",
    "API v2 will maintain backwards compatibility for 6 months",
    "Budget of ₹12K approved for Q4 contractors",
  ],
  tasks: [
    { task: "Draft technical spec for Auth v2", assignee: "Akash", due_date: "Mar 14", priority: "high" },
    { task: "Set up Chroma vector DB staging environment", assignee: "Rahul", due_date: "Mar 12", priority: "high" },
    { task: "Design new dashboard wireframes", assignee: "Priya", due_date: "Mar 18", priority: "medium" },
    { task: "Write API migration guide", assignee: "Dev", due_date: "Mar 21", priority: "low" },
  ],
  topics: [
    { name: "Auth Overhaul", start_time: "00:04", duration_minutes: 14, summary: "OAuth vs JWT debate, decided on JWT with refresh tokens" },
    { name: "Dashboard Analytics", start_time: "00:18", duration_minutes: 11, summary: "New metrics and chart types for the analytics dashboard" },
    { name: "API v2 Design", start_time: "00:29", duration_minutes: 18, summary: "Breaking changes strategy, migration guide plan" },
    { name: "Budget Discussion", start_time: "00:47", duration_minutes: 8, summary: "Q4 contractor budget approved" },
    { name: "Timeline & Milestones", start_time: "00:55", duration_minutes: 3, summary: "Q4 delivery deadlines confirmed" },
  ],
  attendees: ["Akash", "Rahul", "Priya", "Dev"],
  discussion: `The meeting opened with Akash outlining the three strategic priorities for Q4: the authentication system overhaul, the new analytics dashboard, and the API v2 rollout. The team quickly aligned on the overall direction before diving into details.\n\nRahul led the technical discussion on the vector database selection, presenting benchmark results for Chroma against alternatives. The team unanimously agreed that Chroma's open-source nature and Python SDK quality made it the right choice for the project.\n\nPriya presented wireframe concepts for the new dashboard, emphasizing the glassmorphism design language. Dev raised concerns about API backward compatibility and proposed a 6-month transition window, which was accepted by all participants.`,
};

type TabType = "formatted" | "markdown" | "plain";

export default function MinutesPage() {
  const [meeting, setMeeting] = useState<typeof DEMO_MEETING | null>(DEMO_MEETING);
  const [loading, setLoading] = useState(false);
  const [isDemo, setIsDemo] = useState(true);
  const [activeTab, setActiveTab] = useState<TabType>("formatted");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const id = params.get("id");
    if (!id) return;

    setLoading(true);
    setIsDemo(false);
    getMeeting(id)
      .then((data) => {
        setMeeting({
          ...DEMO_MEETING,
          ...data,
          attendees: Array.from(new Set(data.transcript?.map((s) => s.speaker) || [])),
          discussion: data.minutes?.plain_text || DEMO_MEETING.discussion,
        } as any);
      })
      .catch(() => {
        setIsDemo(true);
        setMeeting(DEMO_MEETING);
      })
      .finally(() => setLoading(false));
  }, []);

  function getMarkdown(): string {
    if (!meeting) return "";
    return [
      `# Meeting Minutes: ${meeting.title}`,
      ``,
      `**Date:** ${new Date(meeting.created_at).toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric" })}  `,
      `**Attendees:** ${meeting.attendees.join(", ")}  `,
      `**Duration:** ${Math.floor(meeting.duration / 60)} minutes`,
      ``,
      `---`,
      ``,
      `## Overview`,
      ``,
      meeting.summary,
      ``,
      `## Discussion`,
      ``,
      meeting.discussion,
      ``,
      `## Decisions Made`,
      ``,
      ...meeting.decisions.map((d, i) => `${i + 1}. ${d}`),
      ``,
      `## Action Items`,
      ``,
      `| Task | Assignee | Due Date | Priority |`,
      `|------|----------|----------|----------|`,
      ...meeting.tasks.map((t) => `| ${t.task} | ${t.assignee} | ${t.due_date} | ${t.priority} |`),
      ``,
      `## Topics Timeline`,
      ``,
      ...meeting.topics.map((t) => `- **${t.name}** (${t.start_time}, ${t.duration_minutes}m) — ${t.summary}`),
      ``,
      `---`,
      `*Generated by AI Meeting Intelligence Platform*`,
    ].join("\n");
  }

  function getPlainText(): string {
    if (!meeting) return "";
    return [
      "=".repeat(60),
      `MEETING MINUTES: ${meeting.title.toUpperCase()}`,
      "=".repeat(60),
      `Date      : ${new Date(meeting.created_at).toLocaleDateString()}`,
      `Attendees : ${meeting.attendees.join(", ")}`,
      `Duration  : ${Math.floor(meeting.duration / 60)} minutes`,
      "",
      "OVERVIEW",
      "-".repeat(40),
      meeting.summary,
      "",
      "DECISIONS MADE",
      "-".repeat(40),
      ...meeting.decisions.map((d, i) => `${i + 1}. ${d}`),
      "",
      "ACTION ITEMS",
      "-".repeat(40),
      ...meeting.tasks.map((t) => `[ ] ${t.task} — ${t.assignee} — ${t.due_date}`),
      "",
      "-".repeat(60),
      "Generated by AI Meeting Intelligence Platform",
    ].join("\n");
  }

  function handleCopy() {
    const text = activeTab === "markdown" ? getMarkdown() : getPlainText();
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <p style={{ color: "rgba(240,240,255,0.35)", fontSize: 14 }}>Loading minutes...</p>
      </div>
    );
  }

  if (!meeting) return null;

  const dateStr = new Date(meeting.created_at).toLocaleDateString("en-US", {
    month: "long", day: "numeric", year: "numeric",
  });

  return (
    <div style={{ animation: "fadeIn 0.4s ease" }}>

      {/* ── Header ─────────────────────────────────────────────── */}
      <div className="flex items-start justify-between mb-8">
        <div>
          <h1 className="page-title">Meeting Minutes</h1>
          <p className="page-sub">
            Auto-generated by Gemini AI · generate_meeting_minutes()
            {isDemo && (
              <span className="ml-2 chip chip-violet" style={{ fontSize: 10, verticalAlign: "middle" }}>
                Demo
              </span>
            )}
          </p>
        </div>
        <div className="flex gap-2">
          <button className="btn-ghost text-xs" onClick={handleCopy}>
            {copied ? "✓ Copied!" : "📋 Copy"}
          </button>
          <button
            className="btn-ghost text-xs"
            onClick={() => {
              const blob = new Blob([getPlainText()], { type: "text/plain" });
              const a = document.createElement("a");
              a.href = URL.createObjectURL(blob);
              a.download = `minutes_${meeting.title.replace(/\s+/g, "_").toLowerCase()}.txt`;
              a.click();
            }}
          >
            ⬇ Export TXT
          </button>
          <button
            className="btn-primary text-xs"
            onClick={() => {
              const blob = new Blob([getMarkdown()], { type: "text/markdown" });
              const a = document.createElement("a");
              a.href = URL.createObjectURL(blob);
              a.download = `minutes_${meeting.title.replace(/\s+/g, "_").toLowerCase()}.md`;
              a.click();
            }}
          >
            ⬇ Export MD
          </button>
        </div>
      </div>

      {/* ── View Tabs ───────────────────────────────────────────── */}
      <div className="flex gap-2 mb-6">
        {(["formatted", "markdown", "plain"] as TabType[]).map((tab) => (
          <button
            key={tab}
            onClick={() => setActiveTab(tab)}
            style={{
              padding: "8px 18px",
              borderRadius: 8,
              fontSize: 13,
              fontWeight: 600,
              cursor: "pointer",
              border: "1px solid",
              transition: "all 0.2s",
              textTransform: "capitalize",
              background:
                activeTab === tab
                  ? "linear-gradient(135deg, rgba(232,40,74,0.2), rgba(139,60,247,0.2))"
                  : "transparent",
              borderColor:
                activeTab === tab ? "rgba(232,40,74,0.3)" : "transparent",
              color: activeTab === tab ? "#F0F0FF" : "rgba(240,240,255,0.45)",
            }}
          >
            {tab === "formatted" ? "📄 Formatted" : tab === "markdown" ? "⌨ Markdown" : "📝 Plain Text"}
          </button>
        ))}
      </div>

      {/* ── FORMATTED VIEW ─────────────────────────────────────── */}
      {activeTab === "formatted" && (
        <div className="card">
          {/* Document header */}
          <div style={{ borderBottom: "1px solid rgba(139,60,247,0.2)", paddingBottom: 20, marginBottom: 24 }}>
            <h2
              style={{
                fontFamily: "'Clash Display', sans-serif",
                fontSize: 24,
                fontWeight: 700,
                color: "#F0F0FF",
                marginBottom: 12,
              }}
            >
              {meeting.title}
            </h2>
            <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
              <span className="chip chip-rose">📅 {dateStr}</span>
              <span className="chip chip-violet">
                ⏱ {Math.floor(meeting.duration / 60)} min
              </span>
              <span className="chip chip-blue">
                👥 {meeting.attendees.join(", ")}
              </span>
            </div>
          </div>

          {/* Overview */}
          <Section title="📋 Overview">
            <p style={{ fontSize: 14, color: "rgba(240,240,255,0.8)", lineHeight: 1.8 }}>
              {meeting.summary}
            </p>
          </Section>

          {/* Discussion */}
          <Section title="💬 Discussion">
            {meeting.discussion.split("\n\n").map((para, i) => (
              <p
                key={i}
                style={{
                  fontSize: 14,
                  color: "rgba(240,240,255,0.75)",
                  lineHeight: 1.8,
                  marginBottom: i < meeting.discussion.split("\n\n").length - 1 ? 12 : 0,
                }}
              >
                {para}
              </p>
            ))}
          </Section>

          {/* Decisions */}
          <Section title="⚡ Decisions Made">
            {meeting.decisions.map((d, i) => (
              <div
                key={i}
                style={{
                  display: "flex",
                  gap: 12,
                  padding: "10px 14px",
                  background: "rgba(139,60,247,0.08)",
                  borderRadius: 10,
                  borderLeft: "3px solid #8B3CF7",
                  marginBottom: 8,
                }}
              >
                <span style={{ flexShrink: 0, color: "#8B3CF7", fontWeight: 700 }}>{i + 1}.</span>
                <p style={{ fontSize: 14, color: "rgba(240,240,255,0.85)" }}>{d}</p>
              </div>
            ))}
          </Section>

          {/* Action Items */}
          <Section title="✅ Action Items">
            {meeting.tasks.map((t, i) => (
              <div
                key={i}
                style={{
                  display: "flex",
                  gap: 12,
                  padding: "10px 12px",
                  background: "rgba(26,31,110,0.3)",
                  borderRadius: 10,
                  border: "1px solid rgba(139,60,247,0.12)",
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
                  <p style={{ fontSize: 14, color: "rgba(240,240,255,0.85)" }}>{t.task}</p>
                  <div style={{ display: "flex", gap: 6, marginTop: 5 }}>
                    <span className="chip chip-violet" style={{ fontSize: 10 }}>👤 {t.assignee}</span>
                    <span className="chip chip-blue" style={{ fontSize: 10 }}>📅 {t.due_date}</span>
                    <span
                      className="chip"
                      style={{
                        fontSize: 10,
                        background: t.priority === "high" ? "rgba(232,40,74,0.2)" : "rgba(59,130,246,0.2)",
                        color: t.priority === "high" ? "#F472A0" : "#93C5FD",
                      }}
                    >
                      {t.priority}
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </Section>

          {/* Topics Timeline */}
          <Section title="⏱ Topics Timeline">
            {meeting.topics.map((t, i) => (
              <div
                key={i}
                style={{ display: "flex", alignItems: "flex-start", gap: 14, marginBottom: 10 }}
              >
                <div
                  style={{
                    width: 10,
                    height: 10,
                    borderRadius: "50%",
                    background: `linear-gradient(135deg, #E8284A, #8B3CF7)`,
                    marginTop: 4,
                    flexShrink: 0,
                  }}
                />
                <div>
                  <div style={{ display: "flex", gap: 8, alignItems: "center", marginBottom: 2 }}>
                    <span
                      style={{
                        fontFamily: "'Syne', sans-serif",
                        fontWeight: 700,
                        fontSize: 13,
                        color: "#F0F0FF",
                      }}
                    >
                      {t.name}
                    </span>
                    <span className="chip chip-rose" style={{ fontSize: 10 }}>{t.start_time}</span>
                    <span className="chip chip-violet" style={{ fontSize: 10 }}>{t.duration_minutes}m</span>
                  </div>
                  <p style={{ fontSize: 12, color: "rgba(240,240,255,0.4)" }}>{t.summary}</p>
                </div>
              </div>
            ))}
          </Section>

          {/* Footer */}
          <div
            style={{
              marginTop: 24,
              paddingTop: 16,
              borderTop: "1px solid rgba(139,60,247,0.15)",
              fontSize: 11,
              color: "rgba(240,240,255,0.2)",
              textAlign: "center",
            }}
          >
            Generated by AI Meeting Intelligence Platform · Gemini 1.5 Flash
          </div>
        </div>
      )}

      {/* ── MARKDOWN VIEW ──────────────────────────────────────── */}
      {activeTab === "markdown" && (
        <div className="card">
          <pre
            style={{
              fontSize: 13,
              lineHeight: 1.8,
              color: "rgba(240,240,255,0.75)",
              whiteSpace: "pre-wrap",
              wordBreak: "break-word",
              fontFamily: "'DM Mono', 'Fira Code', monospace",
            }}
          >
            {getMarkdown()}
          </pre>
        </div>
      )}

      {/* ── PLAIN TEXT VIEW ────────────────────────────────────── */}
      {activeTab === "plain" && (
        <div className="card">
          <pre
            style={{
              fontSize: 13,
              lineHeight: 1.8,
              color: "rgba(240,240,255,0.7)",
              whiteSpace: "pre-wrap",
              wordBreak: "break-word",
              fontFamily: "'DM Mono', 'Fira Code', monospace",
            }}
          >
            {getPlainText()}
          </pre>
        </div>
      )}
    </div>
  );
}

// ── Helper component ──────────────────────────────────────────────────────
function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div style={{ marginBottom: 24 }}>
      <div
        style={{
          fontFamily: "'Syne', sans-serif",
          fontSize: 13,
          fontWeight: 700,
          color: "rgba(240,240,255,0.5)",
          textTransform: "uppercase",
          letterSpacing: "0.8px",
          marginBottom: 12,
          borderLeft: "3px solid #E8284A",
          paddingLeft: 12,
        }}
      >
        {title}
      </div>
      {children}
    </div>
  );
}