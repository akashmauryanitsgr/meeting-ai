"use client";

/**
 * chat/page.tsx — Meeting Chat (RAG)
 * ===================================
 * Chat interface to ask questions about any past meeting.
 *
 * Under the hood:
 * 1. User types a question
 * 2. Frontend calls POST /api/chat with the question
 * 3. Backend embeds question with BGE
 * 4. Chroma finds relevant transcript chunks
 * 5. Llama-3 generates a grounded answer
 * 6. Frontend displays the answer
 */

import { useState, useRef, useEffect } from "react";
import { chatWithMeeting } from "../../lib/api";

interface Message {
  role: "user" | "ai";
  text: string;
}

const SUGGESTIONS = [
  "What tasks were assigned?",
  "What was decided about the backend?",
  "Who spoke the most?",
  "When was deployment discussed?",
  "What are the key technical decisions?",
];

export default function ChatPage() {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: "ai",
      text: "👋 Hi! I'm your Meeting Intelligence assistant powered by Llama-3 + Chroma RAG.\n\nI've indexed all your meeting transcripts. Ask me anything about your meetings — tasks, decisions, who said what, and when!",
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [meetingFilter, setMeetingFilter] = useState<string>("all");
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function send(question?: string) {
    const text = question || input.trim();
    if (!text || loading) return;
    setInput("");

    setMessages((prev) => [...prev, { role: "user", text }]);
    setLoading(true);

    try {
      const result = await chatWithMeeting(
        text,
        meetingFilter !== "all" ? meetingFilter : null
      );
      setMessages((prev) => [...prev, { role: "ai", text: result.answer }]);
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: "ai", text: "⚠️ Could not reach the backend. Is it running on port 8000?" },
      ]);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="animate-fade-in">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="page-title">Meeting Chat</h1>
          <p className="page-sub">RAG-powered Q&A — search across all meeting knowledge</p>
        </div>
        <div className="flex items-center gap-2">
          <span className="text-xs" style={{ color: "rgba(240,240,255,0.4)" }}>Scope:</span>
          <select
            className="input-field w-40 text-xs"
            value={meetingFilter}
            onChange={(e) => setMeetingFilter(e.target.value)}
          >
            <option value="all">All Meetings</option>
            <option value="meeting_1">Q4 Roadmap Planning</option>
            <option value="meeting_2">AI Pipeline Review</option>
          </select>
        </div>
      </div>

      {/* Suggestion chips */}
      <div className="flex gap-2 flex-wrap mb-5">
        {SUGGESTIONS.map((s) => (
          <button
            key={s}
            className="btn-ghost text-xs"
            onClick={() => send(s)}
          >
            {s}
          </button>
        ))}
      </div>

      {/* Chat window */}
      <div className="card">
        <div className="card-title">
          💬 Chat
          <span style={{ color: "#4ADE80", textTransform: "none", fontWeight: 400, fontSize: 11, marginLeft: 4 }}>
            ● BGE + Chroma RAG active
          </span>
        </div>

        {/* Messages */}
        <div className="flex flex-col gap-4 min-h-72 max-h-[440px] overflow-y-auto mb-4 pr-2">
          {messages.map((msg, i) => (
            <div key={i} className={`flex gap-3 animate-fade-in ${msg.role === "user" ? "flex-row-reverse" : ""}`}>
              <div
                className="w-9 h-9 rounded-full flex-shrink-0 flex items-center justify-center text-base"
                style={{
                  background:
                    msg.role === "ai"
                      ? "linear-gradient(135deg, #E8284A, #8B3CF7)"
                      : "linear-gradient(135deg, #1A1F6E, #3B82F6)",
                }}
              >
                {msg.role === "ai" ? "🤖" : "👤"}
              </div>
              <div
                className="max-w-[75%] px-4 py-3 rounded-2xl text-sm leading-relaxed whitespace-pre-wrap"
                style={
                  msg.role === "ai"
                    ? {
                        background: "rgba(26,31,110,0.5)",
                        border: "1px solid rgba(139,60,247,0.2)",
                        borderBottomLeftRadius: 4,
                        color: "rgba(240,240,255,0.9)",
                      }
                    : {
                        background:
                          "linear-gradient(135deg, rgba(232,40,74,0.25), rgba(139,60,247,0.25))",
                        border: "1px solid rgba(232,40,74,0.3)",
                        borderBottomRightRadius: 4,
                        color: "#F0F0FF",
                      }
                }
              >
                {msg.text}
              </div>
            </div>
          ))}

          {loading && (
            <div className="flex gap-3">
              <div
                className="w-9 h-9 rounded-full flex-shrink-0 flex items-center justify-center"
                style={{ background: "linear-gradient(135deg, #E8284A, #8B3CF7)" }}
              >
                🤖
              </div>
              <div
                className="px-4 py-3 rounded-2xl flex items-center gap-1"
                style={{
                  background: "rgba(26,31,110,0.5)",
                  border: "1px solid rgba(139,60,247,0.2)",
                  borderBottomLeftRadius: 4,
                }}
              >
                {[0, 1, 2, 3, 4].map((i) => (
                  <div
                    key={i}
                    className="w-1 rounded-full"
                    style={{
                      height: `${12 + Math.sin(i) * 8}px`,
                      background: "linear-gradient(180deg, #E8284A, #8B3CF7)",
                      animation: `wave 1s ease-in-out infinite`,
                      animationDelay: `${i * 0.1}s`,
                    }}
                  />
                ))}
              </div>
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Input */}
        <div
          className="flex gap-3 p-4 rounded-xl"
          style={{
            background: "rgba(13,17,71,0.6)",
            border: "1px solid rgba(139,60,247,0.25)",
          }}
        >
          <input
            className="flex-1 bg-transparent border-none outline-none text-sm"
            style={{ color: "#F0F0FF" }}
            placeholder="Ask about your meetings... e.g. 'What decisions were made about deployment?'"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && send()}
          />
          <button
            className="btn-primary text-xs px-4"
            onClick={() => send()}
            disabled={loading || !input.trim()}
          >
            Send ↑
          </button>
        </div>
      </div>
    </div>
  );
}
