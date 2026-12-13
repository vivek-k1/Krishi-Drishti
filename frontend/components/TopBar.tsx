"use client";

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
  online,
  queued,
  telemetry,
}: {
  mode: Mode;
  lang: Lang;
  view: ViewId;
  onView: (id: ViewId) => void;
  onMode: (mode: Mode) => void;
  onLang: (lang: Lang) => void;
  online: boolean;
  queued: number;
  telemetry: { calls?: number; sarvam?: boolean } | null;
}) {
  const shown = mode === "kisan" ? items.filter((item) => kisanIds.includes(item.id)) : items;
  return (
    <header className="relative z-20 flex flex-wrap items-center justify-between gap-3 px-5 py-4 lg:px-8">
      <div className="min-w-0">
        <img src="/brand/logo.png" alt="KrishiDrishti" className="h-9 w-auto max-w-[210px] object-contain object-left sm:h-11 sm:max-w-[260px]" />
        <p className="mt-1 max-w-[260px] truncate text-[10px] leading-4 text-[#6A756E]">
          {online ? tx(lang, "Online", "ऑनलाइन") : tx(lang, "Offline", "ऑफलाइन")}
          {queued ? ` · ${queued} ${tx(lang, "queued", "कतार")}` : ""}
          {" · "}
          {telemetry?.calls ? `${telemetry.calls} ${tx(lang, "model calls", "मॉडल कॉल")}` : tx(lang, "No model call", "कोई मॉडल कॉल नहीं")}
          {" · "}
          {telemetry?.sarvam ? "Sarvam" : tx(lang, "Text voice", "पाठ आवाज़")}
        </p>
      </div>
      <nav className="order-3 flex w-full justify-center lg:order-none lg:w-auto">
        <div className="nav-dew flex max-w-full gap-0.5 overflow-x-auto rounded-full p-1">
          <span className="nav-dew__glass" aria-hidden />
          <span className="nav-dew__drop" aria-hidden />
          <span className="nav-dew__drop" aria-hidden />
          <span className="nav-dew__drop" aria-hidden />
          {shown.map((item) => {
            const active = view === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => onView(item.id)}
                className={`nav-dew__item ${mode === "kisan" ? "min-h-12" : "h-9"} shrink-0 rounded-full px-3.5 text-[13px] ${active ? "is-active font-medium" : "text-[#3d5a6e] hover:text-[#16324a]"}`}
              >
                {tx(
                  lang,
                  mode === "kisan" && item.id === "overview" ? "Today" : item.en,
                  mode === "kisan" && item.id === "overview" ? "आज" : item.hi,
                )}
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
