/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // Brand color palette: rose-red + pink + violet + navy
        rose: {
          brand: "#E8284A",
          hot: "#FF3C7E",
          dusty: "#F472A0",
        },
        violet: {
          brand: "#8B3CF7",
          deep: "#6D28D9",
        },
        navy: {
          brand: "#1A1F6E",
          deep: "#0D1147",
          darkest: "#080B2A",
        },
        blue: {
          electric: "#3B82F6",
          sky: "#60A5FA",
        },
      },
      fontFamily: {
        display: ["Clash Display", "sans-serif"],
        heading: ["Syne", "sans-serif"],
        body: ["DM Sans", "sans-serif"],
      },
      backgroundImage: {
        "gradient-brand": "linear-gradient(135deg, #E8284A, #8B3CF7)",
        "gradient-full": "linear-gradient(135deg, #FF3C7E 0%, #8B3CF7 50%, #3B82F6 100%)",
        "gradient-app": "linear-gradient(135deg, #080B2A 0%, #0D1147 35%, #130830 65%, #080B2A 100%)",
      },
      animation: {
        "fade-in": "fadeIn 0.4s ease",
        "slide-up": "slideUp 0.3s ease",
        "pulse-glow": "pulseGlow 2s ease-in-out infinite",
      },
      keyframes: {
        fadeIn: {
          "0%": { opacity: "0", transform: "translateY(8px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        slideUp: {
          "0%": { opacity: "0", transform: "translateY(16px)" },
          "100%": { opacity: "1", transform: "translateY(0)" },
        },
        pulseGlow: {
          "0%, 100%": { boxShadow: "0 0 20px rgba(232,40,74,0.3)" },
          "50%": { boxShadow: "0 0 40px rgba(139,60,247,0.5)" },
        },
      },
    },
  },
  plugins: [],
};
