"use client";

/**
 * page.tsx — Home / Landing Page
 * ================================
 * The first page users see. Shows:
 * - Hero section with CTA
 * - AI pipeline diagram
 * - Feature cards
 * - Tech stack showcase
 */

import Link from "next/link";
import { useState, useEffect } from "react";

const PIPELINE_STEPS = [
  { icon: "🎙", label: "Audio", sub: "Upload" },
  { icon: "🔊", label: "Whisper", sub: "STT" },
  { icon: "👥", label: "pyannote", sub: "Speakers" },
  { icon: "📝", label: "Transcript", sub: "Storage" },
  { icon: "✨", label: "Gemini", sub: "Analysis" },
  { icon: "🧮", label: "BGE", sub: "Embeddings" },
  { icon: "🗄", label: "Chroma", sub: "Vector DB" },
  { icon: "💬", label: "RAG Chat", sub: "Q&A" },
];

const FEATURES = [
  {
    icon: "🎙",
    title: "Speech Recognition",
    desc: "Whisper large-v3 delivers industry-leading accuracy on technical vocabulary and accents across 100+ languages.",
    color: "#E8284A",
  },
  {
    icon: "👥",
    title: "Speaker Diarization",
    desc: "pyannote 3.0 automatically segments who spoke when. Rename speakers or map them to saved voice profiles.",
    color: "#8B3CF7",
  },
  {
    icon: "✨",
    title: "Gemini AI Analysis",
    desc: "Google Gemini 1.5 Flash extracts summaries, tasks, decisions, and topic timelines from every meeting.",
    color: "#FF3C7E",
  },
  {
    icon: "💬",
    title: "RAG Meeting Chat",
    desc: "Ask natural questions about any past meeting. Powered by BGE embeddings + Chroma semantic search.",
    color: "#3B82F6",
  },
  {
    icon: "📊",
    title: "Meeting Analytics",
    desc: "Speaking time distribution, topic frequency, health scores — all visualized in a beautiful dashboard.",
    color: "#F472A0",
  },
  {
    icon: "🧠",
    title: "Voice Profiles",
    desc: "Record voice samples for automatic speaker recognition across all future meetings. No manual labeling.",
    color: "#6D28D9",
  },
];

const STATS = [
  { value: "99%", label: "Transcription Accuracy", icon: "🎯" },
  { value: "<3s", label: "Analysis Response Time", icon: "⚡" },
  { value: "100+", label: "Languages Supported", icon: "🌍" },
  { value: "Free", label: "Gemini API Tier", icon: "✅" },
];

export default function HomePage() {
  const [pipelineActive, setPipelineActive] = useState(0);

  // Animate pipeline steps on load
  useEffect(() => {
    const interval = setInterval(() => {
      setPipelineActive((prev) => (prev + 1) % PIPELINE_STEPS.length);
    }, 900);
    return () => clearInterval(interval);
  }, []);

  return (
    <div style={{ animation: "fadeIn 0.5s ease" }}>

      {/* ── HERO ──────────────────────────────────────────────── */}
      <div className="text-center py-16 px-4">
        {/* Eyebrow badge */}
        <div
          className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full text-xs font-bold uppercase tracking-widest mb-8"
          style={{
            background: "rgba(232,40,74,0.12)",
            border: "1px solid rgba(232,40,74,0.3)",
            color: "#F472A0",
            letterSpacing: "1.2px",
          }}
        >
          ⚡ Whisper · Gemini · BGE · Chroma
        </div>

        {/* Main heading */}
        <h1
          style={{
            fontFamily: "'Clash Display', sans-serif",
            fontSize: "clamp(36px, 6vw, 60px)",
            fontWeight: 700,
            lineHeight: 1.08,
            marginBottom: 24,
          }}
        >
          <span
            style={{
              background: "linear-gradient(135deg, #FF3C7E 0%, #8B3CF7 50%, #3B82F6 100%)",
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
              backgroundClip: "text",
            }}
          >
            AI Meeting Intelligence
          </span>
          <br />
          <span style={{ color: "#F0F0FF" }}>Platform</span>
        </h1>

        <p
          className="mx-auto mb-10 leading-relaxed"
          style={{
            maxWidth: 560,
            fontSize: 18,
            color: "rgba(240,240,255,0.5)",
            lineHeight: 1.75,
          }}
        >
          Upload any meeting audio. Get back summaries, action items, decisions,
          topic timelines, and a searchable knowledge base — automatically.
        </p>

        {/* CTA buttons */}
        <div className="flex gap-4 justify-center flex-wrap">
          <Link href="/dashboard" className="btn-primary text-sm px-6 py-3">
            🎤 Upload a Meeting
          </Link>
          <Link href="/history" className="btn-ghost text-sm px-6 py-3">
            📂 View History
          </Link>
          <Link href="/chat" className="btn-ghost text-sm px-6 py-3">
            💬 Try RAG Chat
          </Link>
        </div>
      </div>

      {/* ── STATS ROW ─────────────────────────────────────────── */}
      <div
        className="grid grid-cols-4 gap-4 mb-10"
        style={{ gridTemplateColumns: "repeat(4,1fr)" }}
      >
        {STATS.map((s, i) => (
          <div
            key={i}
            className="card text-center"
            style={{ padding: "20px 16px" }}
          >
            <div style={{ fontSize: 28, marginBottom: 8 }}>{s.icon}</div>
            <div
              style={{
                fontFamily: "'Clash Display', sans-serif",
                fontSize: 28,
                fontWeight: 700,
                background: "linear-gradient(135deg, #FF3C7E, #8B3CF7)",
                WebkitBackgroundClip: "text",
                WebkitTextFillColor: "transparent",
                backgroundClip: "text",
                lineHeight: 1,
                marginBottom: 6,
              }}
            >
              {s.value}
            </div>
            <div style={{ fontSize: 12, color: "rgba(240,240,255,0.4)" }}>
              {s.label}
            </div>
          </div>
        ))}
      </div>

      {/* ── AI PIPELINE DIAGRAM ───────────────────────────────── */}
      <div className="card mb-10">
        <div className="card-title">⚙ AI Processing Pipeline</div>
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: 0,
            overflowX: "auto",
            padding: "8px 0",
          }}
        >
          {PIPELINE_STEPS.map((step, i) => (
            <div key={i} style={{ display: "flex", alignItems: "center", flexShrink: 0 }}>
              <div
                style={{
                  background: pipelineActive === i
                    ? "linear-gradient(135deg, rgba(232,40,74,0.3), rgba(139,60,247,0.3))"
                    : "rgba(26,31,110,0.4)",
                  border: `1px solid ${pipelineActive === i ? "rgba(232,40,74,0.5)" : "rgba(139,60,247,0.25)"}`,
                  borderRadius: 10,
                  padding: "12px 16px",
                  textAlign: "center",
                  minWidth: 90,
                  transition: "all 0.4s ease",
                  transform: pipelineActive === i ? "scale(1.06)" : "scale(1)",
                  boxShadow: pipelineActive === i ? "0 0 20px rgba(232,40,74,0.25)" : "none",
                }}
              >
                <div style={{ fontSize: 22, marginBottom: 4 }}>{step.icon}</div>
                <div style={{ fontSize: 11, fontWeight: 700, color: pipelineActive === i ? "#FF3C7E" : "rgba(240,240,255,0.7)" }}>
                  {step.label}
                </div>
                <div style={{ fontSize: 10, color: "rgba(240,240,255,0.3)", marginTop: 2 }}>
                  {step.sub}
                </div>
              </div>
              {i < PIPELINE_STEPS.length - 1 && (
                <div
                  style={{
                    color: i < pipelineActive ? "#E8284A" : "rgba(139,60,247,0.4)",
                    fontSize: 18,
                    padding: "0 4px",
                    transition: "color 0.4s ease",
                    flexShrink: 0,
                  }}
                >
                  →
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* ── FEATURES GRID ─────────────────────────────────────── */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(3, 1fr)",
          gap: 16,
          marginBottom: 40,
        }}
      >
        {FEATURES.map((f, i) => (
          <div
            key={i}
            className="card"
            style={{
              cursor: "default",
              transition: "all 0.3s ease",
            }}
            onMouseEnter={(e) => {
              (e.currentTarget as HTMLElement).style.transform = "translateY(-4px)";
              (e.currentTarget as HTMLElement).style.borderColor = `${f.color}55`;
            }}
            onMouseLeave={(e) => {
              (e.currentTarget as HTMLElement).style.transform = "translateY(0)";
              (e.currentTarget as HTMLElement).style.borderColor = "";
            }}
          >
            <div style={{ fontSize: 30, marginBottom: 14 }}>{f.icon}</div>
            <div
              style={{
                fontFamily: "'Syne', sans-serif",
                fontSize: 15,
                fontWeight: 700,
                color: "#F0F0FF",
                marginBottom: 8,
              }}
            >
              {f.title}
            </div>
            <p style={{ fontSize: 13, color: "rgba(240,240,255,0.45)", lineHeight: 1.65 }}>
              {f.desc}
            </p>
          </div>
        ))}
      </div>

      {/* ── QUICK START CTA ───────────────────────────────────── */}
      <div
        className="card text-center"
        style={{
          background: "linear-gradient(135deg, rgba(232,40,74,0.12), rgba(139,60,247,0.12))",
          borderColor: "rgba(232,40,74,0.3)",
          padding: "40px 32px",
        }}
      >
        <div style={{ fontSize: 40, marginBottom: 16 }}>🚀</div>
        <h2
          style={{
            fontFamily: "'Clash Display', sans-serif",
            fontSize: 26,
            fontWeight: 700,
            color: "#F0F0FF",
            marginBottom: 10,
          }}
        >
          Ready to analyze your meetings?
        </h2>
        <p style={{ color: "rgba(240,240,255,0.45)", fontSize: 14, marginBottom: 24 }}>
          Get started in seconds. No Ollama, no model downloads — just a free Gemini API key.
        </p>
        <div className="flex gap-3 justify-center flex-wrap">
          <Link href="/dashboard" className="btn-primary">
            🎤 Upload First Meeting
          </Link>
          <a
            href="https://aistudio.google.com/app/apikey"
            target="_blank"
            rel="noopener noreferrer"
            className="btn-ghost"
          >
            🔑 Get Free Gemini Key
          </a>
        </div>
      </div>
    </div>
  );
}