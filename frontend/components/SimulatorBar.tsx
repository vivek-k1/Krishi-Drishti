"use client";

import { tx } from "@/lib/format";
import type { Lang, PlotInput } from "@/lib/types";

const lands = [
  { id: "dismil", label: "150 dismil", unit: "dismil", value: 150, laggi: "6-haath" },
  { id: "4", label: "40 kattha · 4-haath", unit: "kattha", value: 40, laggi: "4-haath" },
  { id: "55", label: "40 kattha · 5.5-haath", unit: "kattha", value: 40, laggi: "5.5-haath" },
  { id: "6", label: "40 kattha · 6-haath", unit: "kattha", value: 40, laggi: "6-haath" },
] as const;

const field = "field mt-1 h-9 w-full rounded-md border border-line bg-canvas px-2 text-[13px] text-ink";

export function SimulatorBar({
  plot,
  lang,
  onChange,
  hideIdentity = false,
}: {
  plot: PlotInput;
  lang: Lang;
  onChange: (patch: Partial<PlotInput>) => void;
  hideIdentity?: boolean;
}) {
  const landId =
    plot.area_unit === "hectare"
      ? "drawn"
      : plot.area_unit === "kattha" && plot.laggi === "4-haath"
        ? "4"
        : plot.area_unit === "kattha" && plot.laggi === "5.5-haath"
          ? "55"
          : plot.area_unit === "kattha"
            ? "6"
            : "dismil";
  return (
    <section className="mb-4 rounded-lg border border-line bg-white px-4 py-3 shadow-none">
      {hideIdentity ? null : (
      <div className="grid gap-3 md:grid-cols-3">
        <label className="text-[11px] font-medium text-muted">
          {tx(lang, "Zone", "क्षेत्र")}
          <select className={field} value={plot.region} onChange={(event) => onChange({ region: event.target.value, crop_override: null })}>
            <option value="dhanbad">Dhanbad · BI-4</option>
            <option value="punjab">Punjab · Zone VI</option>
            <option value="maharashtra">Maharashtra · Zone IX</option>
          </select>
        </label>
        <label className="text-[11px] font-medium text-muted">
          {tx(lang, "Sowing", "बुवाई")}
          <input className={field} type="date" value={plot.sowing_date || ""} onChange={(event) => onChange({ sowing_date: event.target.value || null })} />
        </label>
        <label className="text-[11px] font-medium text-muted">
          {tx(lang, "Mandi ₹/qtl", "मंडी ₹/क्विंटल")}
          <input
            className={`num ${field}`}
            type="number"
            min={0}
            value={plot.mandi_price_per_qtl ?? ""}
            placeholder="MSP"
            onChange={(event) => onChange({ mandi_price_per_qtl: event.target.value ? Number(event.target.value) : null })}
          />
        </label>
      </div>
      )}
      <div className={`${hideIdentity ? "" : "mt-3 "}grid gap-3 md:grid-cols-5`}>
        <Slider label={tx(lang, "Onset delay", "विलंब")} value={plot.onset_delay_weeks} min={0} max={8} step={1} suffix=" wk" onChange={(value) => onChange({ onset_delay_weeks: value })} />
        <Slider label={tx(lang, "Storm", "तूफान")} value={Math.round(plot.storm_probability * 100)} min={0} max={100} step={1} suffix="%" onChange={(value) => onChange({ storm_probability: value / 100 })} />
        <Slider label="pH" value={plot.soil_ph} min={4.2} max={7.8} step={0.1} suffix="" onChange={(value) => onChange({ soil_ph: Math.round(value * 10) / 10 })} />
        {hideIdentity ? null : (
        <label className="text-[11px] font-medium text-muted">
          {tx(lang, "Land", "भूमि")}
          <select className={field} value={plot.toposequence} onChange={(event) => onChange({ toposequence: event.target.value as PlotInput["toposequence"] })}>
            <option value="Tanr">Tanr</option>
            <option value="Baid">Baid</option>
            <option value="Don">Don</option>
          </select>
        </label>
        )}
        <label className="text-[11px] font-medium text-muted">
          {tx(lang, "Area", "क्षेत्रफल")}
          <select
            className={field}
            value={landId}
            onChange={(event) => {
              const chosen = lands.find((item) => item.id === event.target.value);
              if (!chosen) return;
              onChange({ area_unit: chosen.unit, area_value: chosen.value, laggi: chosen.laggi });
            }}
          >
            {plot.area_unit === "hectare" ? <option value="drawn">{plot.area_value} ha</option> : null}
            {lands.map((item) => (
              <option key={item.id} value={item.id}>{item.label}</option>
            ))}
          </select>
        </label>
      </div>
      <label className="mt-3 flex items-center gap-2 text-sm text-secondary">
        <input type="checkbox" className="h-4 w-4 accent-pine" checked={plot.early_withdrawal} onChange={(event) => onChange({ early_withdrawal: event.target.checked })} />
        {tx(lang, "Early withdrawal", "जल्दी वापसी")}
      </label>
    </section>
  );
}

function Slider({
  label,
  value,
  min,
  max,
  step,
  suffix,
  onChange,
}: {
  label: string;
  value: number;
  min: number;
  max: number;
  step: number;
  suffix: string;
  onChange: (value: number) => void;
}) {
  return (
    <label className="text-[11px] font-medium text-muted">
      <span className="flex justify-between">
        <span>{label}</span>
        <span className="num text-ink">{value}{suffix}</span>
      </span>
      <input className="desk-range" type="range" min={min} max={max} step={step} value={value} onChange={(event) => onChange(Number(event.target.value))} />
    </label>
  );
}
