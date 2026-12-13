"use client";

import { CloudSun, FlaskConical, Map, Mic, Sprout, Tractor } from "lucide-react";
import { tx } from "@/lib/format";
import type { Lang, Mode, ViewId } from "@/lib/types";

const items: { id: ViewId; en: string; hi: string; kisanEn: string; kisanHi: string; icon: typeof Map }[] = [
  { id: "overview", en: "Plot", hi: "खेत", kisanEn: "Today", kisanHi: "आज", icon: Tractor },
  { id: "topo", en: "Land", hi: "भूमि", kisanEn: "Land", kisanHi: "भूमि", icon: Map },
  { id: "weather", en: "Weather", hi: "मौसम", kisanEn: "Weather", kisanHi: "मौसम", icon: CloudSun },
  { id: "fertilizer", en: "Fertilizer", hi: "उर्वरक", kisanEn: "Fertilizer", kisanHi: "उर्वरक", icon: FlaskConical },
  { id: "harvest", en: "Harvest", hi: "कटाई", kisanEn: "Harvest", kisanHi: "कटाई", icon: Sprout },
  { id: "voice", en: "Voice", hi: "आवाज़", kisanEn: "Voice", kisanHi: "आवाज़", icon: Mic },
];

const kisanIds: ViewId[] = ["overview", "fertilizer", "voice"];

export function NavRail({ view, lang, mode, onView }: { view: ViewId; lang: Lang; mode: Mode; onView: (id: ViewId) => void }) {
  const shown = mode === "kisan" ? items.filter((item) => kisanIds.includes(item.id)) : items;
  const tall = mode === "kisan" ? "min-h-12" : "h-9";
  return (
    <nav className="flex w-[196px] shrink-0 flex-col gap-0.5 border-r border-line bg-white px-2 py-3">
      {shown.map((item) => {
        const Icon = item.icon;
        const active = view === item.id;
        const label = mode === "kisan" ? tx(lang, item.kisanEn, item.kisanHi) : tx(lang, item.en, item.hi);
        return (
          <button
            key={item.id}
            type="button"
            onClick={() => onView(item.id)}
            className={`${tall} flex items-center gap-2.5 rounded-md px-2.5 text-left text-[13px] ${active ? "bg-elevated font-medium text-ink" : "text-secondary hover:bg-canvas"}`}
          >
            <Icon strokeWidth={1.5} size={16} />
            {label}
          </button>
        );
      })}
    </nav>
  );
}
