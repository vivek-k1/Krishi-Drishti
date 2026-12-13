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
      <body className={`${sans.variable} ${devanagari.variable} ${mono.variable} font-sans antialiased`}>{children}</body>
    </html>
  );
}
