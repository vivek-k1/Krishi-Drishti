import "./globals.css";
import type { Metadata } from "next";
import { Inter, JetBrains_Mono, Noto_Sans_Devanagari } from "next/font/google";

const sans = Inter({ subsets: ["latin"], variable: "--font-sans" });
const devanagari = Noto_Sans_Devanagari({ subsets: ["devanagari"], variable: "--font-deva", weight: ["400", "500", "600"] });
const mono = JetBrains_Mono({ subsets: ["latin"], variable: "--font-mono" });

export const metadata: Metadata = {
  title: "KrishiDrishti",
  description: "Hyperlocal climate, contingency, fertilizer, and harvest decisions for Dhanbad and the 15 agro-climatic zones.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className={`${sans.variable} ${devanagari.variable} ${mono.variable} font-sans antialiased`}>
        <svg width="0" height="0" className="absolute" aria-hidden>
          <filter id="nav-water-refract" x="-20%" y="-20%" width="140%" height="140%">
            <feTurbulence type="fractalNoise" baseFrequency="0.018 0.04" numOctaves="2" seed="3" result="noise">
              <animate attributeName="baseFrequency" dur="14s" values="0.016 0.035;0.022 0.05;0.016 0.035" repeatCount="indefinite" />
            </feTurbulence>
            <feDisplacementMap in="SourceGraphic" in2="noise" scale="18" xChannelSelector="R" yChannelSelector="G" />
          </filter>
        </svg>
        {children}
      </body>
    </html>
  );
}
