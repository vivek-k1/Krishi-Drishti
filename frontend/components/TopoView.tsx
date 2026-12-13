"use client";

import { Bar, CartesianGrid, ComposedChart, Legend, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { inr, tx } from "@/lib/format";
import { axisTick, tipStyle } from "@/lib/chartTheme";
import type { Lang, Mode } from "@/lib/types";
import { Panel } from "./ui";

export function TopoView({
  data,
  lang,
  mode,
  onSelect,
}: {
  data: any;
  lang: Lang;
  mode: Mode;
  onSelect: (patch: { toposequence: "Tanr" | "Baid" | "Don"; onset_delay_weeks: number; early_withdrawal: boolean; crop_override: string | null }) => void;
}) {
  const catena = data.toposequence.catena;
  const active = data.toposequence.jharkhand_name;
  if (mode === "kisan") {
    const cell = data.contingency.table.find((row: any) => row.id === data.contingency.scenario_id)?.lands[data.plot.toposequence];
    return (
      <Panel title={tx(lang, "Your land class", "आपकी भूमि")}>
        <p className="text-lg font-semibold">{active}</p>
        <p className="mt-2 text-sm text-secondary">{cell?.system}</p>
        <p className="mt-1 text-sm">{(cell?.cultivars || []).join(", ")}</p>
      </Panel>
    );
  }
  return (
    <div className="space-y-4">
      <Panel title={tx(lang, "Land class", "भूमि वर्ग")}>
        <Catena active={active} />
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={catena}>
              <CartesianGrid stroke="#E2E6DF" vertical={false} />
              <XAxis dataKey="jharkhand_name" tick={axisTick} />
              <YAxis tick={axisTick} domain={[0, 100]} />
              <YAxis yAxisId="right" orientation="right" tick={axisTick} domain={[0, 12]} />
              <Tooltip contentStyle={tipStyle} />
              <Legend />
              <Bar dataKey="sand_pct" name="Sand %" fill="#9A5B13" />
              <Bar dataKey="clay_pct" name="Clay %" fill="#14452F" />
              <Line yAxisId="right" dataKey="pawc_pct" name="PAWC %" stroke="#1F7A32" strokeWidth={2} dot />
              <Line yAxisId="right" dataKey="mean_ph" name="pH" stroke="#B45309" strokeWidth={2} dot />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </Panel>
      <Panel title={tx(lang, "Soil tests", "मृदा जाँच")}>
        <div className="grid gap-4 lg:grid-cols-2">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={data.deficiency} layout="vertical" margin={{ left: 24 }}>
                <CartesianGrid stroke="#E2E6DF" horizontal={false} />
                <XAxis type="number" domain={[0, 100]} tick={axisTick} />
                <YAxis type="category" dataKey="label" width={90} tick={axisTick} />
                <Tooltip contentStyle={tipStyle} />
                <Bar dataKey="pct" name="Share of samples %" fill="#14452F" />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <ComposedChart data={data.ph_collapse}>
                <CartesianGrid stroke="#E2E6DF" vertical={false} />
                <XAxis dataKey="year" tick={axisTick} />
                <YAxis domain={[4, 6]} tick={axisTick} />
                <Tooltip contentStyle={tipStyle} />
                <Line dataKey="unlimed_ph" name="Unlimed pH" stroke="#B45309" strokeWidth={2} />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>
        <p className="mt-2 text-xs text-muted">{data.ph_collapse_note}</p>
      </Panel>
      <Panel title={tx(lang, "Contingency", "आकस्मिक फसल")}>
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-sm">
            <thead className="bg-elevated text-xs text-secondary">
              <tr>
                <th className="px-3 py-2 font-medium">Scenario</th>
                {["Tanr", "Baid", "Don"].map((land) => (
                  <th key={land} className="px-3 py-2 font-medium">{land}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.contingency.table.map((row: any) => (
                <tr key={row.id} className="border-t border-line">
                  <td className="px-3 py-3 align-top font-medium">{row.label}</td>
                  {["Tanr", "Baid", "Don"].map((land) => {
                    const cell = row.lands[land];
                    return (
                      <td key={land} className={`px-3 py-3 align-top ${cell.active ? "bg-[#F1F4EE] outline outline-1 outline-[#14452F]" : ""}`}>
                        <button
                          type="button"
                          className="min-h-12 w-full rounded-md px-1 text-left hover:bg-white"
                          onClick={() => onSelect({
                            toposequence: land as "Tanr" | "Baid" | "Don",
                            onset_delay_weeks: row.onset_delay_weeks,
                            early_withdrawal: row.early_withdrawal,
                            crop_override: cell.primary_crop === "rice" ? null : cell.primary_crop,
                          })}
                        >
                          <div>{cell.system}</div>
                          <div className="mt-1 text-xs text-secondary">{cell.cultivars.join(", ")}</div>
                          {cell.intercrop ? <div className="mt-1 text-xs text-[#9A5B13]">{cell.intercrop}</div> : null}
                          <div className="num mt-1 text-xs text-muted">
                            MSP {inr(cell.net_msp_per_acre)}/acre · mandi {inr(cell.net_mandi_per_acre)}/acre
                          </div>
                          <div className="mt-1 text-xs text-muted">{tx(lang, "Use this plan", "यह योजना चुनें")} · {cell.primary_crop}</div>
                        </button>
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </div>
  );
}

function Catena({ active }: { active: string }) {
  const tiers = [
    { name: "Tanr", d: "M20 120 L200 78 L210 120 Z", y: 70 },
    { name: "Baid", d: "M200 78 L400 108 L410 140 L190 140 Z", y: 96 },
    { name: "Don", d: "M400 108 L620 132 L620 150 L410 150 Z", y: 124 },
  ];
  return (
    <svg viewBox="0 0 640 170" className="mb-3 h-40 w-full">
      <rect width="640" height="170" fill="#F7F8F6" />
      {tiers.map((tier) => (
        <path key={tier.name} d={tier.d} fill={tier.name === active ? "#9A5B13" : "#E7EDE4"} stroke="#14452F" strokeWidth="1.5" />
      ))}
      <path d="M20 120 C120 40 180 70 210 78 C300 96 360 108 400 108 C500 118 560 128 620 132" fill="none" stroke="#111814" strokeWidth="1.5" />
      {tiers.map((tier) => (
        <text key={tier.name} x={tier.name === "Tanr" ? 70 : tier.name === "Baid" ? 280 : 500} y={tier.y} fill="#111814" fontSize="13" fontFamily="Inter, sans-serif">
          {tier.name}
        </text>
      ))}
    </svg>
  );
}
