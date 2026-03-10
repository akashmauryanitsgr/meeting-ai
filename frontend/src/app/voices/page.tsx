"use client";

/**
 * voices/page.tsx — Voice Profiles Manager
 * ==========================================
 * Add, view, and delete speaker voice profiles.
 * Voice samples are sent to the backend to generate embeddings
 * stored in Chroma for automatic speaker recognition.
 */

import { useState, useEffect } from "react";
import { getVoiceProfiles, deleteVoiceProfile, uploadVoiceProfile, type VoiceProfile } from "../../lib/api";

export default function VoicesPage() {
  const [profiles, setProfiles] = useState<VoiceProfile[]>([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [speakerName, setSpeakerName] = useState("");
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [saving, setSaving] = useState(false);
  const [recording, setRecording] = useState(false);
  const [recordPct, setRecordPct] = useState(0);
  const [recorded, setRecorded] = useState(false);

  useEffect(() => {
    getVoiceProfiles()
      .then(setProfiles)
      .catch(() => setProfiles([]))
      .finally(() => setLoading(false));
  }, []);

  async function handleDelete(profileId: string) {
    await deleteVoiceProfile(profileId).catch(() => {});
    setProfiles((prev) => prev.filter((p) => p.profile_id !== profileId));
  }

  async function handleSave() {
    if (!speakerName.trim()) return;
    setSaving(true);
    try {
      if (audioFile) {
        const profile = await uploadVoiceProfile(audioFile, speakerName);
        setProfiles((prev) => [...prev, profile]);
      } else {
        // Demo: add placeholder profile
        setProfiles((prev) => [
          ...prev,
          {
            profile_id: Date.now().toString(16),
            speaker_name: speakerName,
            sample_file: "demo.wav",
            created_at: new Date().toISOString(),
            meeting_count: 0,
          },
        ]);
      }
      setShowModal(false);
      setSpeakerName("");
      setAudioFile(null);
      setRecorded(false);
    } finally {
      setSaving(false);
    }
  }

  function simulateRecord() {
    setRecording(true);
    setRecordPct(0);
    let p = 0;
    const t = setInterval(() => {
      p += 5;
      setRecordPct(p);
      if (p >= 100) {
        clearInterval(t);
        setRecording(false);
        setRecorded(true);
      }
    }, 750);
  }

  const EMOJIS = ["👨‍💻", "🧑‍🔬", "👩‍🎨", "🧑‍💼", "👩‍💼", "🧑‍🏫"];

  return (
    <div className="animate-fade-in">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="page-title">Voice Profiles</h1>
          <p className="page-sub">Speaker recognition powered by voice embeddings</p>
        </div>
        <button className="btn-primary text-xs" onClick={() => setShowModal(true)}>
          + Add Voice Profile
        </button>
      </div>

      {/* Info card */}
      <div
        className="card mb-6 flex gap-4 items-start"
        style={{ background: "rgba(139,60,247,0.08)", borderColor: "rgba(139,60,247,0.3)" }}
      >
        <div className="text-3xl">🧠</div>
        <div>
          <div className="font-bold text-base mb-1" style={{ fontFamily: "'Syne', sans-serif" }}>
            How Voice Profiles Work
          </div>
          <p className="text-sm leading-relaxed" style={{ color: "rgba(240,240,255,0.5)" }}>
            Record a 10-20s voice sample → ECAPA-TDNN encoder creates a voice embedding →
            stored in Chroma vector DB → matched against meeting speakers at inference time.
            Threshold: 0.82 cosine similarity.
          </p>
        </div>
      </div>

      {loading && (
        <p className="text-sm text-center py-8" style={{ color: "rgba(240,240,255,0.3)" }}>
          Loading profiles...
        </p>
      )}

      {profiles.map((p, idx) => (
        <div
          key={p.profile_id}
          className="flex items-center gap-4 p-5 rounded-2xl border mb-3 transition-all"
          style={{
            background: "linear-gradient(135deg, rgba(26,31,110,0.4), rgba(13,17,71,0.6))",
            borderColor: "rgba(139,60,247,0.2)",
          }}
        >
          <div
            className="w-12 h-12 rounded-xl flex items-center justify-center text-2xl flex-shrink-0"
            style={{ background: "linear-gradient(135deg, #E8284A, #8B3CF7)" }}
          >
            {EMOJIS[idx % EMOJIS.length]}
          </div>
          <div className="flex-1">
            <div className="font-bold text-base mb-1" style={{ fontFamily: "'Syne', sans-serif" }}>
              {p.speaker_name}
            </div>
            <div className="flex gap-2 flex-wrap">
              <span className="chip chip-rose">🎙 1 sample</span>
              <span className="chip chip-violet">📊 {p.meeting_count} meetings</span>
              <span className="chip chip-green">● Active</span>
            </div>
          </div>
          <div className="flex gap-2">
            <button className="btn-ghost text-xs" onClick={() => setShowModal(true)}>
              Add Sample
            </button>
            <button
              className="btn-ghost text-xs"
              style={{ borderColor: "rgba(232,40,74,0.3)", color: "#F472A0" }}
              onClick={() => handleDelete(p.profile_id)}
            >
              Delete
            </button>
          </div>
        </div>
      ))}

      {/* Add Profile Modal */}
      {showModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center"
          style={{ background: "rgba(0,0,0,0.7)", backdropFilter: "blur(4px)" }}
          onClick={() => setShowModal(false)}
        >
          <div
            className="rounded-2xl p-8 w-full max-w-md animate-fade-in"
            style={{
              background: "linear-gradient(135deg, #0D1147, rgba(26,31,110,0.3))",
              border: "1px solid rgba(139,60,247,0.4)",
              boxShadow: "0 40px 100px rgba(0,0,0,0.6)",
            }}
            onClick={(e) => e.stopPropagation()}
          >
            <h2
              className="text-xl font-bold mb-6"
              style={{ fontFamily: "'Clash Display', sans-serif" }}
            >
              🎙 Add Voice Profile
            </h2>

            <input
              className="input-field mb-4"
              placeholder="Speaker name (e.g. Akash)"
              value={speakerName}
              onChange={(e) => setSpeakerName(e.target.value)}
            />

            {/* Record zone */}
            <div
              className="p-6 rounded-xl text-center mb-5"
              style={{
                background: "rgba(232,40,74,0.06)",
                border: "1px dashed rgba(232,40,74,0.4)",
              }}
            >
              {!recording && !recorded && (
                <>
                  <div className="text-4xl mb-3">🎤</div>
                  <p className="text-sm mb-4" style={{ color: "rgba(240,240,255,0.5)" }}>
                    Record a 10-20 second voice sample
                  </p>
                  <button className="btn-primary text-xs" onClick={simulateRecord}>
                    Start Recording
                  </button>
                </>
              )}
              {recording && (
                <>
                  <div className="flex justify-center items-center gap-1 mb-3">
                    {[0,1,2,3,4,5,6,7].map((i) => (
                      <div
                        key={i}
                        className="w-1 rounded-full"
                        style={{
                          height: `${14 + Math.sin(i) * 12}px`,
                          background: "linear-gradient(180deg, #E8284A, #8B3CF7)",
                          animation: "wave 1s ease-in-out infinite",
                          animationDelay: `${i * 0.1}s`,
                        }}
                      />
                    ))}
                  </div>
                  <p className="text-sm mb-3" style={{ color: "#FF3C7E" }}>● Recording…</p>
                  <div className="progress-bar">
                    <div className="progress-fill" style={{ width: `${recordPct}%` }} />
                  </div>
                </>
              )}
              {recorded && (
                <div className="flex items-center justify-center gap-3">
                  <span className="text-green-400 text-xl">✓</span>
                  <span className="text-sm" style={{ color: "#4ADE80" }}>
                    Voice sample recorded!
                  </span>
                </div>
              )}
            </div>

            <p className="text-xs mb-4" style={{ color: "rgba(240,240,255,0.3)" }}>
              Or upload an audio file:
            </p>
            <input
              type="file"
              accept="audio/*"
              className="input-field mb-5 cursor-pointer"
              onChange={(e) => setAudioFile(e.target.files?.[0] || null)}
            />

            <div className="flex gap-3">
              <button className="btn-ghost flex-1" onClick={() => setShowModal(false)}>
                Cancel
              </button>
              <button
                className="btn-primary flex-1 justify-center"
                onClick={handleSave}
                disabled={saving || (!recorded && !audioFile) || !speakerName.trim()}
                style={{ opacity: saving || (!recorded && !audioFile) || !speakerName.trim() ? 0.5 : 1 }}
              >
                {saving ? "Saving..." : "Save Profile"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
