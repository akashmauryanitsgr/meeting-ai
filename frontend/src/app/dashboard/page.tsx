"use client";

/**
 * dashboard/page.tsx — Main Dashboard
 * =====================================
 * The core interface for uploading meetings and viewing AI analysis results.
 *
 * Features:
 * - Audio file upload with drag-and-drop
 * - Speaker diarization mode selection
 * - Summary type selector (short / long / technical)
 * - Live transcript panel
 * - Action items with completion tracking
 * - Decisions panel
 * - Topic timeline visualization
 *
 * API calls:
 *   POST /api/meetings/upload — triggers full AI pipeline
 *   POST /api/meetings/summary — regenerates summary on type change
 */

import { useState, useCallback } from "react";
import { uploadMeeting, getMeetingSummary, getMeeting, waitForJob, type Meeting } from "../../lib/api";


type DiarizeMode = "basic" | "manual" | "voice-profile";
type SummaryType = "short" | "long" | "technical";

const PROCESSING_STEPS = [
  { icon: "🎙", label: "Transcribing with Whisper large-v3..." },
  { icon: "👥", label: "Running speaker diarization (pyannote 3.0)..." },
  { icon: "🦙", label: "Analyzing with Llama-3 — extracting insights..." },
  { icon: "🧮", label: "Generating BGE embeddings..." },
  { icon: "🗄", label: "Storing in Chroma vector DB..." },
  { icon: "✅", label: "Meeting intelligence ready!" },
];

const SPEAKER_COLORS: Record<string, { bg: string; color: string }> = {
  default0: { bg: "rgba(232,40,74,0.2)", color: "#FF3C7E" },
  default1: { bg: "rgba(139,60,247,0.2)", color: "#C4B5FD" },
  default2: { bg: "rgba(59,130,246,0.2)", color: "#93C5FD" },
  default3: { bg: "rgba(244,114,160,0.2)", color: "#FBCFE8" },
};

function getSpeakerColor(name: string, index: number) {
  return SPEAKER_COLORS[`default${index % 4}`] || SPEAKER_COLORS["default0"];
}

export default function DashboardPage() {
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [processing, setProcessing] = useState(false);
  const [processStep, setProcessStep] = useState(0);
  const [meeting, setMeeting] = useState<Meeting | null>(null);
  const [error, setError] = useState("");

  // Settings
  const [title, setTitle] = useState("");
  const [diarize, setDiarize] = useState(true);
  const [diarizeMode, setDiarizeMode] = useState<DiarizeMode>("basic");
  const [summaryType, setSummaryType] = useState<SummaryType>("short");

  // UI state
  const [completedTasks, setCompletedTasks] = useState<Set<number>>(new Set());
  const [summary, setSummary] = useState("");
  const [summaryLoading, setSummaryLoading] = useState(false);

  // Unique speaker name → color index mapping
  const speakerColorMap: Record<string, number> = {};
  let colorIdx = 0;

  // ── File Handling ──────────────────────────────────────────────────────

  async function startProcessing(audioFile: File) {
    setFile(audioFile);
    setProcessing(true);
    setProcessStep(0);
    setError("");

    try {
      // File server pe bhejo — TURANT job_id milega (0.1s)
      const { job_id } = await uploadMeeting(
        audioFile,
        title || audioFile.name.replace(/\.[^.]+$/, ""),
        diarize,
        diarizeMode,
      );

      // Har 2.5s pe status check karo — tab change karo koi farak nahi
      const result = await waitForJob(job_id, (status) => {
        setProcessStep(status.step_index);
      });

      // Done — meeting data fetch karo
      if (result.status === "done" && result.meeting_id) {
        const meetingData = await getMeeting(result.meeting_id);
        setMeeting(meetingData);
        setSummary(meetingData.summary);
        setProcessStep(PROCESSING_STEPS.length);
      }
    } catch (err: any) {
      const msg = err?.message || err?.response?.data?.detail || "Processing failed. Is the backend running?";
      setError(msg);
    } finally {
      setProcessing(false);
    }
  }

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const dropped = e.dataTransfer.files[0];
    if (dropped) startProcessing(dropped);
  }, []);

  async function changeSummaryType(type: SummaryType) {
    setSummaryType(type);
    if (!meeting) return;
    setSummaryLoading(true);
    try {
      const newSummary = await getMeetingSummary(meeting.meeting_id, type);
      setSummary(newSummary);
    } catch {
      setSummary("Could not regenerate summary. LLM unavailable.");
    } finally {
      setSummaryLoading(false);
    }
  }

  // ── Render: Processing state ───────────────────────────────────────────
  if (processing) {
    const progress = Math.round((processStep / PROCESSING_STEPS.length) * 100);
    return (
      <div className="animate-fade-in">
        <div className="mb-8">
          <h1 className="page-title">Processing Meeting</h1>
          <p className="page-sub">AI pipeline is analyzing your audio</p>
        </div>
        <div className="card max-w-lg">
          <div className="flex items-center gap-4 mb-6">
            <div className="text-4xl">🎙</div>
            <div>
              <div className="font-bold">{file?.name}</div>
              <div className="text-xs mt-1" style={{ color: "rgba(240,240,255,0.4)" }}>
                {diarize ? `${diarizeMode} diarization enabled` : "No diarization"}
              </div>
            </div>
          </div>
          <div className="progress-bar mb-1">
            <div className="progress-fill" style={{ width: `${progress}%` }} />
          </div>
          <div className="text-right text-xs mb-5" style={{ color: "rgba(240,240,255,0.35)" }}>
            {progress}%
          </div>
          <div className="flex flex-col gap-2">
            {PROCESSING_STEPS.slice(0, processStep + 1).map((step, i) => (
              <div
                key={i}
                className="flex items-center gap-3 p-3 rounded-xl"
                style={{ background: "rgba(26,31,110,0.3)" }}
              >
                <span className="text-lg">{step.icon}</span>
                <span className="text-sm flex-1" style={{ color: "rgba(240,240,255,0.75)" }}>
                  {step.label}
                </span>
                <span style={{ color: i < processStep ? "#4ADE80" : "rgba(240,240,255,0.3)" }}>
                  {i < processStep ? "✓" : "..."}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  // ── Render: Meeting results ────────────────────────────────────────────
  if (meeting) {
    const speakers = Array.from(new Set(meeting.transcript.map((s) => s.speaker)));
    speakers.forEach((s, i) => (speakerColorMap[s] = i));

    const topicColors = ["#E8284A", "#8B3CF7", "#FF3C7E", "#3B82F6", "#F472A0"];

    return (
      <div className="animate-fade-in">
        {/* Header */}
        <div className="flex items-start justify-between mb-8">
          <div>
            <h1 className="page-title">{meeting.title}</h1>
            <p className="page-sub">
              {meeting.duration
                ? `${Math.floor(meeting.duration / 60)}m ${meeting.duration % 60}s`
                : "—"}{" "}
              · {meeting.speaker_count} speakers
            </p>
          </div>
          <div className="flex gap-2">
            <button
              className="btn-ghost text-xs"
              onClick={() => { setMeeting(null); setFile(null); }}
            >
              ↑ New Upload
            </button>
            <a href="/insights" className="btn-primary text-xs">
              📊 View Insights
            </a>
          </div>
        </div>

        {/* Transcript + Summary row */}
        <div className="grid grid-cols-2 gap-5 mb-5">
          {/* Transcript */}
          <div className="card">
            <div className="card-title">📝 Transcript</div>
            <div className="max-h-72 overflow-y-auto flex flex-col gap-0">
              {meeting.transcript.map((seg, i) => {
                const col = getSpeakerColor(seg.speaker, speakerColorMap[seg.speaker] ?? 0);
                const mins = Math.floor(seg.start / 60);
                const secs = Math.floor(seg.start % 60);
                return (
                  <div
                    key={i}
                    className="flex gap-3 py-3 border-b"
                    style={{ borderColor: "rgba(139,60,247,0.1)" }}
                  >
                    <span
                      className="text-[10px] font-mono flex-shrink-0 pt-1"
                      style={{ color: "rgba(240,240,255,0.3)" }}
                    >
                      {String(mins).padStart(2, "0")}:{String(secs).padStart(2, "0")}
                    </span>
                    <span
                      className="chip flex-shrink-0 text-[11px]"
                      style={{ background: col.bg, color: col.color }}
                    >
                      {seg.speaker}
                    </span>
                    <p className="text-sm flex-1 leading-relaxed" style={{ color: "rgba(240,240,255,0.8)" }}>
                      {seg.text}
                    </p>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Summary */}
          <div className="card">
            <div className="card-title">📋 AI Summary</div>
            <select
              className="input-field mb-4 appearance-none cursor-pointer"
              value={summaryType}
              onChange={(e) => changeSummaryType(e.target.value as SummaryType)}
            >
              <option value="short">Short Summary</option>
              <option value="long">Long Summary</option>
              <option value="technical">Technical Summary</option>
            </select>
            {summaryLoading ? (
              <div className="text-sm" style={{ color: "rgba(240,240,255,0.4)" }}>
                Regenerating with Llama-3...
              </div>
            ) : (
              <p className="text-sm leading-relaxed whitespace-pre-wrap" style={{ color: "rgba(240,240,255,0.85)" }}>
                {summary}
              </p>
            )}
          </div>
        </div>

        {/* Tasks + Decisions/Topics row */}
        <div className="grid grid-cols-2 gap-5">
          {/* Tasks */}
          <div className="card">
            <div className="card-title">✅ Action Items ({meeting.tasks.length})</div>
            {meeting.tasks.map((task, i) => (
              <div
                key={i}
                className="flex items-start gap-3 p-3 rounded-xl border mb-2 transition-all"
                style={{
                  background: "rgba(26,31,110,0.3)",
                  borderColor: completedTasks.has(i) ? "rgba(74,222,128,0.2)" : "rgba(139,60,247,0.15)",
                }}
              >
                <div
                  className="w-4 h-4 rounded flex-shrink-0 mt-0.5 cursor-pointer border-2 flex items-center justify-center transition-all"
                  style={{
                    background: completedTasks.has(i) ? "linear-gradient(135deg,#E8284A,#8B3CF7)" : "transparent",
                    borderColor: completedTasks.has(i) ? "transparent" : "rgba(232,40,74,0.4)",
                  }}
                  onClick={() => {
                    const next = new Set(completedTasks);
                    next.has(i) ? next.delete(i) : next.add(i);
                    setCompletedTasks(next);
                  }}
                >
                  {completedTasks.has(i) && (
                    <span className="text-white text-[9px] font-bold">✓</span>
                  )}
                </div>
                <div className="flex-1">
                  <p
                    className="text-sm"
                    style={{
                      textDecoration: completedTasks.has(i) ? "line-through" : "none",
                      color: completedTasks.has(i) ? "rgba(240,240,255,0.3)" : "rgba(240,240,255,0.9)",
                    }}
                  >
                    {task.task}
                  </p>
                  <div className="flex gap-2 mt-1 flex-wrap">
                    <span className="chip chip-violet">👤 {task.assignee}</span>
                    <span className="chip chip-blue">📅 {task.due_date}</span>
                    <span
                      className="chip"
                      style={{
                        background: task.priority === "high" ? "rgba(232,40,74,0.2)" : task.priority === "medium" ? "rgba(244,114,160,0.2)" : "rgba(59,130,246,0.2)",
                        color: task.priority === "high" ? "#F472A0" : task.priority === "medium" ? "#FBCFE8" : "#93C5FD",
                      }}
                    >
                      ● {task.priority}
                    </span>
                  </div>
                </div>
              </div>
            ))}
          </div>

          <div className="flex flex-col gap-5">
            {/* Decisions */}
            <div className="card">
              <div className="card-title">⚡ Decisions ({meeting.decisions.length})</div>
              {meeting.decisions.map((d, i) => (
                <div
                  key={i}
                  className="flex items-start gap-3 p-3 rounded-xl mb-2"
                  style={{ background: "rgba(139,60,247,0.08)", borderLeft: "3px solid #8B3CF7" }}
                >
                  <span className="text-base flex-shrink-0">⚡</span>
                  <p className="text-sm" style={{ color: "rgba(240,240,255,0.85)" }}>{d}</p>
                </div>
              ))}
            </div>

            {/* Topics */}
            <div className="card">
              <div className="card-title">⏱ Topic Timeline</div>
              {meeting.topics.map((topic, i) => (
                <div key={i} className="flex items-center gap-3 mb-3">
                  <span className="text-xs w-10 flex-shrink-0 tabular-nums" style={{ color: "rgba(240,240,255,0.35)" }}>
                    {topic.start_time}
                  </span>
                  <div className="flex-1 h-7 rounded overflow-hidden" style={{ background: "rgba(139,60,247,0.1)" }}>
                    <div
                      className="h-full rounded flex items-center px-3 text-xs font-semibold text-white"
                      style={{
                        width: `${Math.max(35, (topic.duration_minutes / 20) * 100)}%`,
                        background: `linear-gradient(90deg, ${topicColors[i % topicColors.length]}CC, ${topicColors[(i + 1) % topicColors.length]}88)`,
                      }}
                    >
                      {topic.name}
                    </div>
                  </div>
                  <span className="text-xs w-10 text-right flex-shrink-0" style={{ color: "rgba(240,240,255,0.35)" }}>
                    {topic.duration_minutes}m
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  // ── Render: Upload form ────────────────────────────────────────────────
  return (
    <div className="animate-fade-in">
      <div className="mb-8">
        <h1 className="page-title">Upload Meeting</h1>
        <p className="page-sub">Drop an audio file to start AI analysis</p>
      </div>

      {error && (
        <div
          className="mb-5 p-4 rounded-xl text-sm"
          style={{ background: "rgba(232,40,74,0.1)", border: "1px solid rgba(232,40,74,0.3)", color: "#F472A0" }}
        >
          ⚠ {error}
        </div>
      )}

      <div className="grid grid-cols-2 gap-5">
        {/* Upload zone */}
        <div>
          <input
            className="input-field mb-4"
            placeholder="Meeting title (optional)"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
          />

          <div
            className="rounded-2xl p-12 text-center cursor-pointer transition-all duration-300"
            style={{
              border: `2px dashed ${dragging ? "rgba(232,40,74,0.9)" : "rgba(232,40,74,0.4)"}`,
              background: dragging ? "rgba(232,40,74,0.1)" : "rgba(232,40,74,0.04)",
            }}
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={handleDrop}
            onClick={() => document.getElementById("fileInput")?.click()}
          >
            <div className="text-5xl mb-4">🎙</div>
            <div className="font-bold text-lg mb-2" style={{ fontFamily: "'Syne', sans-serif" }}>
              Drop your meeting audio here
            </div>
            <p className="text-sm mb-5" style={{ color: "rgba(240,240,255,0.4)" }}>
              MP3, WAV, M4A, OGG · Max 500 MB
            </p>
            <button className="btn-primary">Choose File</button>
            <input
              id="fileInput"
              type="file"
              accept="audio/*"
              className="hidden"
              onChange={(e) => e.target.files?.[0] && startProcessing(e.target.files[0])}
            />
          </div>
        </div>

        {/* Settings */}
        <div className="flex flex-col gap-4">
          {/* Diarization */}
          <div className="card">
            <div className="card-title">👥 Speaker Detection</div>
            <label className="flex items-center gap-3 cursor-pointer mb-4">
              <div
                className="w-10 h-5 rounded-full relative transition-all duration-300 flex-shrink-0"
                style={{ background: diarize ? "linear-gradient(135deg,#E8284A,#8B3CF7)" : "rgba(255,255,255,0.1)" }}
                onClick={() => setDiarize(!diarize)}
              >
                <div
                  className="absolute top-0.5 w-4 h-4 bg-white rounded-full transition-all duration-300"
                  style={{ left: diarize ? "calc(100% - 18px)" : "2px" }}
                />
              </div>
              <span className="text-sm">Enable Speaker Diarization</span>
            </label>

            {diarize && (
              <div className="flex flex-col gap-2 ml-12">
                {(["basic", "manual", "voice-profile"] as DiarizeMode[]).map((m) => (
                  <label key={m} className="flex items-center gap-2 cursor-pointer text-sm">
                    <div
                      className="w-3.5 h-3.5 rounded-full border-2 transition-all flex-shrink-0"
                      style={{
                        background: diarizeMode === m ? "#E8284A" : "transparent",
                        borderColor: diarizeMode === m ? "#E8284A" : "rgba(240,240,255,0.3)",
                      }}
                      onClick={() => setDiarizeMode(m)}
                    />
                    <span style={{ color: "rgba(240,240,255,0.7)", textTransform: "capitalize" }}>
                      {m === "basic" ? "Basic (Speaker_1, Speaker_2...)" : m === "manual" ? "Manual Labeling" : "Voice Profile Recognition"}
                    </span>
                  </label>
                ))}
              </div>
            )}
          </div>

          {/* Summary type */}
          <div className="card">
            <div className="card-title">📋 Default Summary Type</div>
            <select
              className="input-field appearance-none"
              value={summaryType}
              onChange={(e) => setSummaryType(e.target.value as SummaryType)}
            >
              <option value="short">Short Summary</option>
              <option value="long">Long Summary</option>
              <option value="technical">Technical Summary</option>
            </select>
          </div>

          {/* Backend functions */}
          <div className="card">
            <div className="card-title">⚙ Backend Functions</div>
            {[
              "transcribe_audio()",
              "detect_speakers()",
              "generate_summary()",
              "extract_tasks()",
              "extract_decisions()",
              "detect_topics()",
              "generate_meeting_minutes()",
            ].map((fn) => (
              <div
                key={fn}
                className="flex items-center gap-2 py-1.5 border-b text-xs"
                style={{ borderColor: "rgba(139,60,247,0.1)" }}
              >
                <span className="font-mono" style={{ color: "#F472A0" }}>{fn}</span>
                <span className="ml-auto" style={{ color: "#4ADE80" }}>ready</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}