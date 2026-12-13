"use client";

import { useState } from "react";
import { Bar, CartesianGrid, ComposedChart, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { parseLeaf, verifyChemical } from "@/lib/api";
import { axisTick, tipStyle } from "@/lib/chartTheme";
import { pct, tx } from "@/lib/format";
import type { Lang, Mode } from "@/lib/types";
import { Panel, StatusBadge } from "./ui";

const probes = [
  { label: "Monocrotophos 36% SL", query: "Recommend Monocrotophos 36% SL", crop: "rice", state: "Jharkhand", basmati: false },
  { label: "Tricyclazole on Punjab Basmati", query: "Spray Tricyclazole on Punjab Basmati", crop: "basmati", state: "Punjab", basmati: true },
  { label: "Phorate granules", query: "Use Phorate granules", crop: "rice", state: "Jharkhand", basmati: false },
];

export function WeatherView({ data, lang, mode }: { data: any; lang: Lang; mode: Mode }) {
  const [hour, setHour] = useState<any>(data.spray.hours[0]);
  const [verdict, setVerdict] = useState<any>(null);
  const [leaf, setLeaf] = useState<any>(null);
  const daily = data.weather.daily || [];
  return (
    <div className="space-y-4">
      {mode === "agronomist" ? (
        <Panel title={tx(lang, "Rain ensemble", "वर्षा समूह")}>
          <p className="mb-2 text-xs text-muted">
            {data.weather.stale ? data.weather.staleness.reason : `${data.weather.member_count} members · ${data.weather.model || "ecmwf_ifs025"}`}
          </p>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={daily}>
                <CartesianGrid stroke="#E2E6DF" vertical={false} />
                <XAxis dataKey="date" tick={axisTick} />
                <YAxis tick={axisTick} unit=" mm" />
                <Tooltip contentStyle={tipStyle} />
                <Line dataKey="p90" name="P90 mm" stroke="#0369A1" dot={false} strokeWidth={1.5} />
                <Line dataKey="p10" name="P10 mm" stroke="#0369A1" dot={false} strokeDasharray="4 3" />
                <Bar dataKey="p50" name="Median mm" fill="#14452F" />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-2 flex flex-wrap gap-2 text-xs">
            <span className="rounded-md border border-line px-2 py-1">10 mm</span>
            <span className="rounded-md border border-line px-2 py-1">25 mm</span>
            <span className="rounded-md border border-line px-2 py-1">45 mm</span>
            <span className="text-muted">{daily[0]?.confidence || "Medium — re-check 48h prior"}</span>
            <span className="num text-muted">Live P(24h ≥ 25 mm) {pct(data.weather.risk?.p_24h_ge_25, 0)}</span>
          </div>
        </Panel>
      ) : null}
      <Panel title={tx(lang, "Spray hours", "स्प्रे घंटे")}>
        <p className="mb-3 text-sm text-ink">
          {lang === "hi" ? data.spray.next_open?.reason_hi : data.spray.next_open?.reason}
          {data.spray.next_open?.time ? <span className="num"> · {data.spray.next_open.time}</span> : null}
        </p>
        <div className="grid gap-1" style={{ gridTemplateColumns: "repeat(24, minmax(0, 1fr))" }}>
          {data.spray.hours.map((item: any) => (
            <button
              key={item.hour_index}
              type="button"
              onClick={() => setHour(item)}
              className={`h-8 rounded-md border ${item.status === "GREEN" ? "border-[#BBF7D0] bg-[#F0FDF4]" : item.status === "AMBER" ? "border-[#FDE68A] bg-[#FFFBEB]" : "border-[#FECACA] bg-[#FEF2F2]"} ${hour?.hour_index === item.hour_index ? "outline outline-1 outline-[#14452F]" : ""}`}
              aria-label={`${item.time} ${item.status}`}
            />
          ))}
        </div>
        {hour ? (
          <div className="mt-3 text-sm text-secondary">
            <StatusBadge status={hour.status}>{hour.status}</StatusBadge>
            <span className="num ml-2">{hour.time}</span>
            <span className="num ml-2">wind {hour.wind_kmh} km/h</span>
            <span className="num ml-2">ΔT {hour.delta_t_c}°C</span>
            <span className="num ml-2">{hour.temp_c}°C</span>
            <span className="ml-2">{hour.rainfast}</span>
            <p className="mt-1">{(hour.flags || []).join(" · ") || tx(lang, "Inside the spray band.", "स्प्रे सीमा के अंदर।")}</p>
          </div>
        ) : null}
      </Panel>
      <Panel title={tx(lang, "Leaf", "पत्ती")}>
        <label className="inline-flex min-h-12 cursor-pointer items-center rounded-md border border-line px-4 text-sm">
          {tx(lang, "Upload a leaf", "पत्ती अपलोड करें")}
          <input
            type="file"
            accept="image/*"
            className="hidden"
            onChange={async (event) => {
              const file = event.target.files?.[0];
              if (file) setLeaf(await parseLeaf(file));
            }}
          />
        </label>
        {leaf ? (
          <div className="mt-3 text-sm text-secondary">
            <p>{lang === "hi" && leaf.finding_hi && leaf.source !== "claude-sonnet-5-5" ? leaf.finding_hi : leaf.finding}</p>
            {leaf.next_step ? <p className="mt-2">{leaf.next_step}</p> : null}
            <p className="mt-2 text-xs text-muted">{leaf.source}{leaf.confidence ? ` · ${leaf.confidence}` : ""}</p>
          </div>
        ) : null}
      </Panel>
      <ul className="divide-y divide-line border-y border-line">
        {data.pests.alerts.map((alert: any) => (
          <li key={alert.pest} className="flex items-baseline justify-between gap-4 py-2.5">
            <div>
              <p className="text-sm text-ink">{alert.pest}</p>
              <p className="text-xs text-muted">{alert.rule}</p>
            </div>
            <StatusBadge status={alert.risk === "HIGH" ? "RED" : "GREEN"}>{alert.risk}</StatusBadge>
          </li>
        ))}
      </ul>
      {mode === "agronomist" ? (
        <Panel title={tx(lang, "Named product", "नाम वाला रसायन")}>
          <div className="flex flex-wrap gap-2">
            {probes.map((probe) => (
              <button
                key={probe.label}
                type="button"
                className="min-h-12 rounded-md border border-line px-3 text-sm hover:bg-elevated"
                onClick={async () => setVerdict(await verifyChemical(probe.query, probe.crop, probe.state, probe.basmati))}
              >
                {probe.label}
              </button>
            ))}
          </div>
          {verdict ? (
            <div className="mt-3 text-sm">
              <StatusBadge status={verdict.allowed ? "GREEN" : "RED"}>{verdict.verdict}</StatusBadge>
              <p className="mt-2">{verdict.citation}</p>
              <p className="mt-2 text-secondary">{verdict.ipm_first?.[0]}</p>
              <p className="mt-2 text-xs text-muted">{verdict.label_warning}</p>
            </div>
          ) : null}
        </Panel>
      ) : null}
    </div>
  );
}
