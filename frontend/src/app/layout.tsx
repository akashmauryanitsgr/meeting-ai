/**
 * layout.tsx — Root App Layout
 * ============================
 * Wraps every page with:
 * - Global font imports (Clash Display, Syne, DM Sans)
 * - Global styles
 * - Sidebar navigation
 * - Background mesh gradients
 */

import type { Metadata } from "next";
import "./globals.css";
import Sidebar from "../components/Sidebar";

export const metadata: Metadata = {
  title: "MeetingAI — AI Meeting Intelligence Platform",
  description: "Transform meetings into structured intelligence with Whisper, Llama-3, and RAG",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <head>
        <link
          href="https://fonts.googleapis.com/css2?family=Clash+Display:wght@400;500;600;700&family=Syne:wght@400;500;600;700;800&family=DM+Sans:ital,wght@0,300;0,400;0,500;0,600;1,400&display=swap"
          rel="stylesheet"
        />
      </head>
      <body className="bg-navy-darkest text-white font-body antialiased">
        {/* Ambient background mesh gradients */}
        <div className="fixed inset-0 z-0 bg-gradient-app" />
        <div
          className="fixed top-[-20%] left-[-10%] w-[60%] h-[60%] z-0 pointer-events-none"
          style={{
            background: "radial-gradient(ellipse, rgba(232,40,74,0.1) 0%, transparent 70%)",
            filter: "blur(60px)",
            animation: "drift1 12s ease-in-out infinite alternate",
          }}
        />
        <div
          className="fixed bottom-[-20%] right-[-10%] w-[70%] h-[70%] z-0 pointer-events-none"
          style={{
            background: "radial-gradient(ellipse, rgba(139,60,247,0.12) 0%, transparent 70%)",
            filter: "blur(80px)",
            animation: "drift2 15s ease-in-out infinite alternate",
          }}
        />

        {/* App layout */}
        <div className="relative z-10 flex min-h-screen">
          <Sidebar />
          <main className="flex-1 overflow-y-auto p-8 pl-10">
            {children}
          </main>
        </div>
      </body>
    </html>
  );
}
