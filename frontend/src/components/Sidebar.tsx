"use client";

/**
 * Sidebar.tsx — Main Navigation Sidebar
 * ======================================
 * The left-side navigation for the dashboard.
 *
 * Uses Next.js usePathname() to highlight the active route.
 * Links styled with rose/violet/navy brand palette.
 */

import Link from "next/link";
import { usePathname } from "next/navigation";

const NAV_ITEMS = [
  { href: "/", icon: "🏠", label: "Home" },
  { href: "/dashboard", icon: "🎛", label: "Dashboard" },
  { href: "/live", icon: "🔴", label: "Live Recording", badge: "NEW" },
  { href: "/insights", icon: "📊", label: "Insights" },
  { href: "/chat", icon: "💬", label: "Meeting Chat", badge: "RAG" },
  { href: "/history", icon: "📂", label: "History", badge: "3" },
  { href: "/minutes", icon: "📄", label: "Minutes" },
  { href: "/voices", icon: "🧠", label: "Voice Profiles" },
];

const AI_STACK = ["Whisper", "Llama-3", "Chroma", "BGE", "pyannote"];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside
      className="w-60 flex-shrink-0 flex flex-col sticky top-0 h-screen"
      style={{
        background: "linear-gradient(180deg, rgba(26,31,110,0.5) 0%, rgba(13,17,71,0.7) 100%)",
        backdropFilter: "blur(20px)",
        borderRight: "1px solid rgba(232,40,74,0.2)",
      }}
    >
      {/* Logo */}
      <div
        className="px-6 py-7"
        style={{ borderBottom: "1px solid rgba(139,60,247,0.2)" }}
      >
        <div className="flex items-center gap-3">
          <div
            className="w-9 h-9 rounded-xl flex items-center justify-center text-xl"
            style={{ background: "linear-gradient(135deg, #E8284A, #8B3CF7)" }}
          >
            🎙
          </div>
          <span
            className="text-lg font-bold"
            style={{
              fontFamily: "'Clash Display', sans-serif",
              background: "linear-gradient(135deg, #FF3C7E, #8B3CF7, #3B82F6)",
              WebkitBackgroundClip: "text",
              WebkitTextFillColor: "transparent",
              backgroundClip: "text",
            }}
          >
            MeetingAI
          </span>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 flex flex-col gap-1">
        <p
          className="text-[10px] font-bold uppercase tracking-[1.5px] px-3 py-2 mb-1"
          style={{ color: "rgba(240,240,255,0.28)" }}
        >
          Navigation
        </p>
        {NAV_ITEMS.map((item) => {
          const isActive = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className="flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all duration-200 border relative overflow-hidden"
              style={{
                color: isActive ? "#F0F0FF" : "rgba(240,240,255,0.55)",
                background: isActive
                  ? "linear-gradient(135deg, rgba(232,40,74,0.2), rgba(139,60,247,0.2))"
                  : "transparent",
                borderColor: isActive ? "rgba(232,40,74,0.35)" : "transparent",
              }}
            >
              {/* Active left accent bar */}
              {isActive && (
                <div
                  className="absolute left-0 top-0 bottom-0 w-0.5 rounded-r"
                  style={{ background: "linear-gradient(180deg, #E8284A, #8B3CF7)" }}
                />
              )}
              <span>{item.icon}</span>
              <span className="flex-1">{item.label}</span>
              {item.badge && (
                <span
                  className="text-[10px] font-bold px-2 py-0.5 rounded-full text-white"
                  style={{ background: "linear-gradient(135deg, #E8284A, #8B3CF7)" }}
                >
                  {item.badge}
                </span>
              )}
            </Link>
          );
        })}
      </nav>

      {/* Footer: AI stack + user */}
      <div
        className="p-4"
        style={{ borderTop: "1px solid rgba(139,60,247,0.2)" }}
      >
        <p
          className="text-[10px] text-center uppercase tracking-wider mb-2"
          style={{ color: "rgba(240,240,255,0.2)" }}
        >
          AI Stack
        </p>
        <div className="flex flex-wrap gap-1.5 justify-center mb-4">
          {AI_STACK.map((tech) => (
            <span key={tech} className="chip chip-violet text-[10px]">
              {tech}
            </span>
          ))}
        </div>

        {/* User chip */}
        <div
          className="flex items-center gap-3 px-3 py-2.5 rounded-xl cursor-pointer"
          style={{
            background: "rgba(139,60,247,0.1)",
            border: "1px solid rgba(139,60,247,0.2)",
          }}
        >
          <div
            className="w-8 h-8 rounded-full flex items-center justify-center text-sm font-bold flex-shrink-0"
            style={{ background: "linear-gradient(135deg, #E8284A, #8B3CF7)" }}
          >
            A
          </div>
          <div>
            <div className="text-sm font-semibold text-white">Akash</div>
            <div className="text-[11px]" style={{ color: "rgba(240,240,255,0.35)" }}>
              Pro Plan
            </div>
          </div>
        </div>
      </div>
    </aside>
  );
}