"use client";

import { Leaf } from "lucide-react";
import { tx } from "@/lib/format";
import type { Lang, Mode, ViewId } from "@/lib/types";

const items: { id: ViewId; en: string; hi: string }[] = [
  { id: "overview", en: "Plot", hi: "खेत" },
  { id: "topo", en: "Land", hi: "भूमि" },
  { id: "weather", en: "Weather", hi: "मौसम" },
  { id: "fertilizer", en: "Fertilizer", hi: "उर्वरक" },
  { id: "harvest", en: "Harvest", hi: "कटाई" },
  { id: "voice", en: "Voice", hi: "आवाज़" },
];

const kisanIds: ViewId[] = ["overview", "fertilizer", "voice"];

export function TopBar({
  mode,
  lang,
  view,
  onView,
  onMode,
  onLang,
}: {
  mode: Mode;
  lang: Lang;
  view: ViewId;
  onView: (id: ViewId) => void;
  onMode: (mode: Mode) => void;
  onLang: (lang: Lang) => void;
}) {
  const shown = mode === "kisan" ? items.filter((item) => kisanIds.includes(item.id)) : items;
  return (
    <header className="relative z-20 flex flex-wrap items-center justify-between gap-3 px-5 py-4 lg:px-8">
      <div className="flex items-center gap-2">
        <span className="grid h-9 w-9 place-items-center rounded-2xl bg-[#1F7A32] text-white shadow-sm">
          <Leaf size={16} strokeWidth={1.5} />
        </span>
        <span className="text-[15px] font-semibold tracking-tight text-[#1A1F1C]">KrishiDrishti</span>
      </div>
      <nav className="order-3 flex w-full justify-center lg:order-none lg:w-auto">
        <div className="flex max-w-full gap-0.5 overflow-x-auto rounded-full bg-white/75 p-1 shadow-[0_10px_30px_rgba(30,50,30,0.08)] backdrop-blur-md">
          {shown.map((item) => {
            const active = view === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onView(item.id)}
                className={`${mode === "kisan" ? "min-h-12" : "h-9"} shrink-0 rounded-full px-3.5 text-[13px] ${active ? "bg-white font-medium text-[#1A1F1C] shadow-sm" : "text-[#6A756E] hover:text-[#1A1F1C]"}`}
              >
                {tx(lang, item.en, item.hi)}
              </button>
            );
          })}
        </div>
      </nav>
      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={() => onLang(lang === "en" ? "hi" : "en")}
          className="grid h-10 w-10 place-items-center rounded-2xl bg-white text-[12px] font-medium text-[#1A1F1C] shadow-[0_8px_24px_rgba(30,50,30,0.08)]"
        >
          {lang === "en" ? "EN" : "हि"}
        </button>
        <button
          type="button"
          onClick={() => onMode(mode === "agronomist" ? "kisan" : "agronomist")}
          className="grid h-10 min-w-10 place-items-center rounded-2xl bg-white px-3 text-[12px] font-medium text-[#1A1F1C] shadow-[0_8px_24px_rgba(30,50,30,0.08)]"
        >
          {mode === "agronomist" ? tx(lang, "Kisan", "किसान") : tx(lang, "Desk", "डेस्क")}
        </button>
      </div>
    </header>
  );
}
