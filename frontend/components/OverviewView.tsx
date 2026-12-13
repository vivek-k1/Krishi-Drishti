"use client";

import dynamic from "next/dynamic";
import { useState } from "react";
import { gateText, inr, num, pct, tx } from "@/lib/format";
import type { Lang, Mode, PlotInput } from "@/lib/types";
import { SimulatorBar } from "./SimulatorBar";
import { Num } from "./ui";

const FieldMap = dynamic(() => import("./FieldMap").then((mod) => mod.FieldMap), { ssr: false });

const tilePhotos = ["/photos/leaf-tile.jpg", "/photos/soil.jpg", "/photos/sprout.jpg", "/photos/rice.jpg"];

export function OverviewView({
  data,
  lang,
  mode,
  onPlot,
  onAreaHa,
  onSpeak,
  plot,
  onChange,
  onReset,
  kept,
  onKeep,
  onClearKeep,
}: {
  data: any;
  lang: Lang;
  mode: Mode;
  onPlot: (land: "Tanr" | "Baid" | "Don") => void;
  onAreaHa: (hectares: number) => void;
  onSpeak: () => void;
  plot: PlotInput;
  onChange: (patch: Partial<PlotInput>) => void;
  onReset: () => void;
  kept: any;
  onKeep: () => void;
  onClearKeep: () => void;
}) {
  const [grid, setGrid] = useState(false);
  const [sqm, setSqm] = useState(0);
  const [showMap, setShowMap] = useState(false);
  const forecast = data.urea_gate;
  const scenario = data.scenario_gate;
  const harvest = data.harvest;
  const irr = data.irrigation?.next;
  const place = String(data.plot.name).split(",")[0].split("—")[0].trim();
  const protectedPct = harvest.protected_pct === null || harvest.protected_pct === undefined ? null : Number(harvest.protected_pct);
  const zone = plot.region === "punjab" ? "Punjab · Zone VI" : plot.region === "maharashtra" ? "Maharashtra · Zone IX" : "Dhanbad · BI-4";
  const control = mode === "kisan" ? "field mt-1 min-h-12 w-full rounded-2xl border border-[#E3E8E0] bg-white px-2 text-sm" : "field mt-1 h-9 w-full rounded-2xl border border-[#E3E8E0] bg-white px-2 text-[13px]";
  const facts = [
    { en: "Area", hi: "क्षेत्रफल", value: `${num(data.plot.area?.hectares, 2)} ha` },
    { en: "pH", hi: "पीएच", value: num(data.shc?.ph, 1) },
    { en: "Onset", hi: "विलंब", value: `${data.plot.onset_delay_weeks} wk` },
    { en: "Soil N", hi: "नाइट्रोजन", value: `${num(data.shc?.n, 0)} kg/ha` },
  ];
  const bagLine = data.fertilizer.bags_due
    ? null
    : lang === "hi"
      ? data.fertilizer.coverage_short_hi || data.fertilizer.coverage_note_hi
      : data.fertilizer.coverage_short || data.fertilizer.coverage_note;

  return (
    <div>
      <div className="grid items-start gap-4 lg:grid-cols-12">
        <div className="lg:col-span-5 lg:row-start-1">
          <p className="flex items-center gap-2 text-xs text-[#3d8f45]">
            <span className="h-1.5 w-1.5 rounded-sm bg-[#7ED321]" />
            {zone}
          </p>
          <h1 className="mt-3 text-[44px] font-semibold leading-[0.95] tracking-tight text-[#1A1F1C] sm:text-[56px]">
            {place}
            <br />
            {data.plot.toposequence} {data.plot.crop}
          </h1>
          <p className="mt-4 max-w-md text-sm leading-6 text-[#5E6B63]">{gateText(forecast, lang, "advice")}</p>
          <div className="mt-4 grid max-w-md grid-cols-2 gap-2">
            <label className="text-[11px] text-[#6A756E]">
              {tx(lang, "Zone", "क्षेत्र")}
              <select className={control} value={plot.region} onChange={(event) => onChange({ region: event.target.value, crop_override: null })}>
                <option value="dhanbad">Dhanbad · BI-4</option>
                <option value="punjab">Punjab · Zone VI</option>
                <option value="maharashtra">Maharashtra · Zone IX</option>
              </select>
            </label>
            <label className="text-[11px] text-[#6A756E]">
              {tx(lang, "Land", "भूमि")}
              <select className={control} value={plot.toposequence} onChange={(event) => onChange({ toposequence: event.target.value as PlotInput["toposequence"] })}>
                <option value="Tanr">Tanr</option>
                <option value="Baid">Baid</option>
                <option value="Don">Don</option>
              </select>
            </label>
            <label className="text-[11px] text-[#6A756E]">
              {tx(lang, "Sowing", "बुवाई")}
              <input className={control} type="date" value={plot.sowing_date || ""} onChange={(event) => onChange({ sowing_date: event.target.value || null })} />
            </label>
            <label className="text-[11px] text-[#6A756E]">
              {tx(lang, "Mandi ₹/qtl", "मंडी ₹/क्विंटल")}
              <input className={`num ${control}`} type="number" min={0} placeholder="MSP" value={plot.mandi_price_per_qtl ?? ""} onChange={(event) => onChange({ mandi_price_per_qtl: event.target.value ? Number(event.target.value) : null })} />
            </label>
          </div>
          <div className="mt-3 flex flex-wrap gap-2">
            <button type="button" onClick={onReset} className="min-h-12 rounded-full bg-[#1B4332] px-4 text-sm text-white">
              {tx(lang, "Baid rice example", "बैद धान उदाहरण")}
            </button>
            <button type="button" onClick={onKeep} className="min-h-12 rounded-full bg-white px-4 text-sm text-[#1A1F1C]">
              {tx(lang, "Keep this plan", "यह योजना रखें")}
            </button>
          </div>
        </div>

        <div className="relative lg:col-span-4 lg:col-start-5 lg:row-span-2 lg:row-start-1">
          <div className="pointer-events-none absolute left-1/2 top-10 h-72 w-72 -translate-x-1/2 rounded-full bg-[#c6f58a]/55 blur-[64px]" />
          <img src="/photos/hero-leaf.png?v=3" alt="" className="leaf-photo relative z-10 mx-auto h-[440px] w-auto max-w-full object-contain" />
          <p className="absolute left-0 top-[46%] z-20 hidden text-sm text-[#3c4a42] lg:block">
            <span className="num text-base text-[#1A1F1C]">{irr ? `${num(irr.dr_mm, 1)} mm` : "—"}</span>
            <br />
            {tx(lang, "Root zone", "जड़ क्षेत्र")}
          </p>
          <p className="absolute right-0 top-[38%] z-20 hidden text-right text-sm text-[#3c4a42] lg:block">
            <span className="num text-base text-[#1A1F1C]">{pct(forecast.p_48h_ge_45, 0)}</span>
            <br />
            P48
          </p>
        </div>

        <div className="flex justify-center lg:col-span-3 lg:col-start-10 lg:row-start-1 lg:justify-end">
          <Ring percent={protectedPct} label={tx(lang, "Protected", "सुरक्षा")} />
        </div>

        <section className="rounded-3xl border border-white/80 bg-white/80 p-4 shadow-[0_18px_50px_rgba(30,50,30,0.08)] backdrop-blur-md lg:col-span-4 lg:row-start-2">
          <h2 className="text-sm font-medium text-[#1A1F1C]">{tx(lang, "Urea window", "यूरिया खिड़की")}</h2>
          <div className="mt-3 flex w-fit gap-1 rounded-full bg-[#eef3ea] p-1 text-[11px]">
            <span className="rounded-full bg-white px-2.5 py-1 shadow-sm">24h · {pct(forecast.p_24h_ge_25, 0)}</span>
            <span className="px-2.5 py-1 text-[#6A756E]">48h · {pct(forecast.p_48h_ge_45, 0)}</span>
          </div>
          <p className="mt-4 text-sm leading-6 text-[#1A1F1C]">{gateText(forecast, lang, "title")}</p>
          <p className="mt-4 text-sm font-medium text-[#1A1F1C]">{tx(lang, "This plot", "यह खेत")}</p>
          <div className="mt-2 grid grid-cols-2 gap-2">
            {facts.map((fact, index) => (
              <div key={fact.en} className="flex items-center gap-2 rounded-2xl bg-[#f4f7f2] p-2">
                <img src={tilePhotos[index]} alt="" className="h-10 w-10 rounded-xl object-cover" />
                <span>
                  <span className="block text-xs text-[#1A1F1C]">{tx(lang, fact.en, fact.hi)}</span>
                  <span className="num block text-[10px] text-[#6A756E]">{fact.value}</span>
                </span>
              </div>
            ))}
          </div>
        </section>

        <section className="overflow-hidden rounded-3xl border border-white/80 bg-white/75 shadow-[0_18px_50px_rgba(30,50,30,0.08)] backdrop-blur-md lg:col-span-4 lg:col-start-9 lg:row-start-2">
          <div className="flex items-start justify-between p-4">
            <div>
              <p className="text-xs text-[#6A756E]">{tx(lang, "Harvest", "कटाई")}</p>
              <p className="mt-1 text-[11px] text-[#3d8f45]">{harvest.decision === "harvest_now" ? tx(lang, "Cut now", "अभी काटें") : tx(lang, "Wait", "रुकें")}</p>
            </div>
            <img src="/photos/rice.jpg" alt="" className="h-16 w-24 rounded-2xl object-cover" />
          </div>
          <div className="px-4 pb-4">
            <p className="num text-[40px] leading-none tracking-tight text-[#1A1F1C]">{inr(harvest.protected_inr)}</p>
            <p className="mt-2 text-xs text-[#5E6B63]">
              {bagLine ? (
                bagLine
              ) : (
                <>
                  DAP <Num>{inr(data.fertilizer.dap_plan.total_inr)}</Num>
                  {" · SSP "}
                  <Num>{inr(data.fertilizer.ssp_plan.total_inr)}</Num>
                </>
              )}
            </p>
            {mode === "kisan" ? (
              <button type="button" onClick={onSpeak} className="mt-4 min-h-12 w-full rounded-2xl bg-[#1F7A32] text-sm text-white">
                {tx(lang, "Speak", "बोलें")}
              </button>
            ) : null}
          </div>
        </section>

        <section className="rounded-3xl border border-white/80 bg-white/80 p-4 shadow-[0_18px_50px_rgba(30,50,30,0.08)] backdrop-blur-md lg:col-span-6 lg:col-start-4">
          <div className="flex items-center justify-between gap-3">
            <h2 className="text-sm font-medium text-[#1A1F1C]">{tx(lang, "Spray window", "स्प्रे खिड़की")}</h2>
            <span className="rounded-full bg-[#e8f6df] px-2 py-1 text-[11px] text-[#1F7A32]">{data.spray?.next_open?.status || "—"}</span>
          </div>
          <p className="mt-2 text-xs leading-5 text-[#5E6B63]">{lang === "hi" ? data.spray?.next_open?.reason_hi : data.spray?.next_open?.reason}</p>
          <div className="mt-3 flex gap-1">
            {(data.spray?.hours || []).slice(0, 18).map((hour: { hour_index: number; status: string }) => (
              <span
                key={hour.hour_index}
                className="h-2 flex-1 rounded-full"
                style={{ background: hour.status === "GREEN" ? "#8ed44a" : hour.status === "AMBER" ? "#e4b15a" : "#e7b4b4" }}
              />
            ))}
          </div>
          <div className="mt-3 flex items-center justify-between">
            <button type="button" className="text-xs text-[#1F7A32]" onClick={() => setShowMap((value) => !value)}>
              {showMap ? tx(lang, "Hide the field", "खेत छिपाएँ") : tx(lang, "Show the field", "खेत देखें")}
            </button>
            <span className="text-[11px] text-[#6A756E]">{gateText(scenario, lang, "title")}</span>
          </div>
        </section>
      </div>

      {kept ? (
        <section className="mt-4 grid gap-3 md:grid-cols-2">
          <PlanSnap title={tx(lang, "Now", "अभी")} snap={data} lang={lang} />
          <PlanSnap title={tx(lang, "Kept", "रखी हुई")} snap={kept} lang={lang} />
          <button type="button" onClick={onClearKeep} className="min-h-12 text-left text-sm text-[#1F7A32] md:col-span-2">
            {tx(lang, "Clear the kept plan", "रखी योजना हटाएँ")}
          </button>
        </section>
      ) : null}

      {showMap ? (
        <section className="mt-4 overflow-hidden rounded-3xl border border-white/80 bg-white shadow-[0_18px_50px_rgba(30,50,30,0.08)]">
          <div className="flex items-center justify-between px-4 py-3">
            <p className="text-sm font-medium">{data.plot.name}</p>
            <button type="button" className="text-xs text-[#5E6B63]" onClick={() => setGrid((value) => !value)}>
              {grid ? tx(lang, "Hide grid", "ग्रिड छिपाएँ") : tx(lang, "Show grid", "ग्रिड")}
            </button>
          </div>
          <FieldMap showGrid={grid} onPlot={onPlot} onArea={setSqm} mapClass="h-[360px]" />
          <div className="flex items-center justify-between px-4 py-3 text-xs text-[#5E6B63]">
            <span>{sqm > 0 ? <Num>{(sqm / 10000).toFixed(3)} ha</Num> : tx(lang, "Sample rectangles on the plateau.", "पठार पर नमूना आकृतियाँ।")}</span>
            {sqm > 0 ? (
              <button type="button" className="h-9 rounded-full bg-[#1F7A32] px-3 text-white" onClick={() => onAreaHa(Math.round((sqm / 10000) * 1000) / 1000)}>
                {tx(lang, "Use this area", "यह क्षेत्र लें")}
              </button>
            ) : null}
          </div>
        </section>
      ) : null}

      {mode === "agronomist" ? (
        <details className="mt-4 rounded-3xl bg-white/70 p-4 shadow-[0_18px_50px_rgba(30,50,30,0.06)]">
          <summary className="cursor-pointer text-sm font-medium text-[#1A1F1C]">{tx(lang, "Adjust this plot", "इस खेत को बदलें")}</summary>
          <div className="mt-3">
            <SimulatorBar plot={plot} lang={lang} onChange={onChange} hideIdentity />
          </div>
        </details>
      ) : (
        <button type="button" onClick={onSpeak} className="mt-4 min-h-12 w-full rounded-3xl bg-[#1F7A32] text-sm text-white lg:hidden">
          {tx(lang, "Speak", "बोलें")}
        </button>
      )}
    </div>
  );
}

function PlanSnap({ title, snap, lang }: { title: string; snap: any; lang: Lang }) {
  const fert = snap.fertilizer;
  const bags = fert.bags_due
    ? `DAP ${inr(fert.dap_plan.total_inr)} · SSP ${inr(fert.ssp_plan.total_inr)}`
    : lang === "hi"
      ? fert.coverage_short_hi || fert.coverage_note_hi
      : fert.coverage_short || fert.coverage_note;
  return (
    <article className="rounded-3xl bg-white/80 p-4">
      <p className="text-xs text-[#6A756E]">{title}</p>
      <p className="mt-1 text-sm font-medium text-[#1A1F1C]">
        {snap.plot.toposequence} {snap.plot.crop}
        {snap.plot.worked_example ? ` · ${tx(lang, "worked example", "उदाहरण")}` : ""}
      </p>
      <p className="num mt-2 text-2xl text-[#1A1F1C]">{inr(snap.harvest.protected_inr)}</p>
      <p className="mt-2 text-xs leading-5 text-[#5E6B63]">{bags}</p>
    </article>
  );
}

function Ring({ percent, label }: { percent: number | null; label: string }) {
  const r = 62;
  const c = 2 * Math.PI * r;
  const shown = percent === null ? 0 : Math.max(0, Math.min(100, percent));
  const dash = (shown / 100) * c;
  return (
    <div className="w-[210px] text-center">
      <div className="relative mx-auto h-[210px] w-[210px]">
        <svg viewBox="0 0 160 160" className="h-full w-full drop-shadow-[0_0_18px_rgba(142,212,74,0.55)]" role="img" aria-label={`${num(shown, 1)} percent ${label}`}>
          <defs>
            <linearGradient id="leafRing" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#D8F5A2" />
              <stop offset="55%" stopColor="#8ED44A" />
              <stop offset="100%" stopColor="#5BB82E" />
            </linearGradient>
          </defs>
          <circle cx="80" cy="80" r={r} fill="none" stroke="#E5F3D4" strokeWidth="14" />
          <circle
            cx="80"
            cy="80"
            r={r}
            fill="none"
            stroke="url(#leafRing)"
            strokeWidth="14"
            strokeLinecap="round"
            strokeDasharray={`${dash} ${c - dash}`}
            transform="rotate(-90 80 80)"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="num text-4xl font-medium text-[#67b32a]">{percent === null ? "—" : `${num(shown, 0)}%`}</span>
          <span className="mt-1 text-xs text-[#6A756E]">{label}</span>
        </div>
      </div>
    </div>
  );
}
