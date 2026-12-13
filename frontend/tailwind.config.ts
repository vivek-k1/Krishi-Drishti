import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#F7F8F6",
        pine: "#14452F",
        pineink: "#0F3524",
        ink: "#111814",
        secondary: "#45524B",
        muted: "#64726A",
        line: "#E2E6DF",
        elevated: "#F1F4EE",
        ochre: "#9A5B13",
        terra: "#B45309",
      },
      fontFamily: {
        sans: ["var(--font-sans)", "var(--font-deva)", "sans-serif"],
        mono: ["var(--font-mono)", "ui-monospace", "monospace"],
      },
      borderRadius: {
        md: "6px",
        lg: "8px",
      },
    },
  },
  plugins: [],
};

export default config;
