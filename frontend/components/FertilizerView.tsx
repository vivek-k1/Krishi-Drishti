"use client";

import { useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { parseShc } from "@/lib/api";
import { axisTick, tipStyle } from "@/lib/chartTheme";
import { gateText, inr, tx } from "@/lib/format";
import type { Lang, Mode } from "@/lib/types";
import { Num, Panel } from "./ui";

export function FertilizerView({
  data,
  lang,
  mode,
  onShc,
}: {
  data: any;
  lang: Lang;
  mode: Mode;
  onShc: (shc: Record<string, number | string>) => void;
}) {
  const [note, setNote] = useState("");
  const fert = data.fertilizer;
  const showBags = Boolean(fert.bags_due) && fert.dap_plan.lines.length > 0;
  const coverage = (lang === "hi" ? fert.coverage_note_hi : fert.coverage_note) || fert.coverage_note || "";
  const dap = showBags ? Object.fromEntries(fert.dap_plan.lines.map((line: any) => [line.product, line])) : {};
  const ssp = showBags ? Object.fromEntries(fert.ssp_plan.lines.map((line: any) => [line.product, line])) : {};
  const costRows = showBags
    ? [
        { plan: "DAP", Urea: dap["Neem-coated urea"].cost_inr, Phosphate: dap["DAP 18-46-0"].cost_inr, MOP: dap.MOP.cost_inr },
        { plan: "SSP", Urea: ssp["Neem-coated urea"].cost_inr, Phosphate: ssp["SSP 0-16-0"].cost_inr, MOP: ssp.MOP.cost_inr },
      ]
    : [];
  async function onFile(file: File) {
    const parsed = await parseShc(file);
    setNote(parsed.source === "claude-sonnet-5-5" ? "Sonnet 5.5 read the card. Bounds were checked in Python." : parsed.note || parsed.error || parsed.source);
    if (parsed.shc) onShc(parsed.shc);
  }
  return (
    <div className="space-y-4">
      <Panel title={tx(lang, "Soil Health Card", "मृदा स्वास्थ्य कार्ड")}>
        <div className="flex flex-wrap gap-2">
          <label className="min-h-12 cursor-pointer rounded-md bg-pine px-4 py-3 text-sm text-white">
            {tx(lang, "Upload SHC photo", "कार्ड फोटो")}
            <input type="file" accept="image/*" className="hidden" onChange={(event) => event.target.files?.[0] && onFile(event.target.files[0])} />
          </label>
          <button type="button" className="min-h-12 rounded-md border border-line px-4 text-sm" onClick={() => onShc({ ...data.shc, source: "sample_dhanbad_baid" })}>
            {tx(lang, "Load sample Dhanbad SHC", "नमूना धनबाद कार्ड")}
          </button>
        </div>
        <dl className="mt-4 grid grid-cols-3 gap-x-4 gap-y-3 text-sm md:grid-cols-6">
          {["ph", "ec", "oc", "n", "p", "k", "s", "zn", "b", "fe", "mn", "cu"].map((key) => (
            <div key={key}>
              <dt className="text-xs text-muted">{key}</dt>
              <dd className="num text-ink">{data.shc[key]}</dd>
            </div>
          ))}
        </dl>
        {note ? <p className="mt-2 text-xs text-muted">{note}</p> : null}
        {mode === "kisan" ? (
          <p className="mt-3 text-sm">
            {showBags ? (
              <>
                DAP <Num>{inr(fert.dap_plan.total_inr)}</Num> · SSP <Num>{inr(fert.ssp_plan.total_inr)}</Num>
              </>
            ) : (
              coverage
            )}
            {fert.lime.required ? ` · ${tx(lang, "furrow lime", "नाली में चूना")} ${fert.lime.bags_50kg}` : ""}
          </p>
        ) : null}
      </Panel>
      {mode === "agronomist" ? (
        <>
          <Panel title={tx(lang, "Bags", "बोरियाँ")}>
            {showBags ? (
            <>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={costRows}>
                  <CartesianGrid stroke="#E2E6DF" vertical={false} />
                  <XAxis dataKey="plan" tick={axisTick} />
                  <YAxis tick={axisTick} />
                  <Tooltip contentStyle={tipStyle} />
                  <Bar dataKey="Urea" stackId="a" fill="#14452F" />
                  <Bar dataKey="Phosphate" stackId="a" fill="#9A5B13" />
                  <Bar dataKey="MOP" stackId="a" fill="#5E6B63" />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="mt-3 grid gap-3 md:grid-cols-2 text-sm">
              <BagList title={`DAP ${inr(fert.dap_plan.total_inr)}`} lines={fert.dap_plan.lines} />
              <BagList title={`SSP ${inr(fert.ssp_plan.total_inr)}`} lines={fert.ssp_plan.lines} />
            </div>
            <p className="mt-3 text-sm text-secondary">
              SSP costs <Num>{inr(fert.ssp_extra_inr)}</Num> more and adds <Num>{fert.ssp_plan.sulphur_kg} kg S</Num> and <Num>{fert.ssp_plan.calcium_kg} kg Ca</Num>.
              {tx(lang, "Furrow lime", "नाली में चूना")} <Num>{fert.lime.bags_50kg}</Num> {tx(lang, "bags, from the soil card.", "बोरी, मिट्टी कार्ड से।")} {tx(lang, "Borax", "बोरेक्स")} <Num>{fert.boron.borax_kg} kg</Num>.
              {fert.plot_npk_ratio ? (
                <> Plot N:P2O5:K2O <Num>{fert.plot_npk_ratio.n} : {fert.plot_npk_ratio.p2o5} : 1</Num>.</>
              ) : null}
            </p>
            </>
            ) : (
              <p className="text-sm leading-6 text-secondary">{coverage}</p>
            )}
            {!showBags ? (
              <p className="mt-3 text-sm text-secondary">
                {tx(lang, "Furrow lime", "नाली में चूना")} <Num>{fert.lime.bags_50kg}</Num> {tx(lang, "bags. Borax", "बोरी। बोरेक्स")} <Num>{fert.boron.borax_kg} kg</Num>. {tx(lang, "Both follow the soil card.", "दोनों मिट्टी कार्ड से हैं।")}
              </p>
            ) : null}
          </Panel>
          <Panel title={tx(lang, "Kattha laggi", "कट्ठा लग्गी")}>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.kattha_chart.bars} layout="vertical" margin={{ left: 24 }}>
                  <CartesianGrid stroke="#E2E6DF" horizontal={false} />
                  <XAxis type="number" tick={axisTick} />
                  <YAxis type="category" dataKey="laggi" width={90} tick={axisTick} />
                  <Tooltip contentStyle={tipStyle} />
                  <Bar dataKey="implied_hectares" name="Implied ha" fill="#B45309" />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <p className="mt-2 text-sm text-secondary">
              {data.kattha_chart.kattha_count_at_6_haath} kattha on the 6-haath laggi. Reading the same count as 4-haath is a <Num>2.25× / 225%</Num> area error. {data.kattha_chart.note}
            </p>
          </Panel>
        </>
      ) : null}
      <Panel title={tx(lang, "Splits", "किस्तें")}>
        {fert.splits.length === 0 ? <p className="text-sm text-secondary">{coverage}</p> : null}
        <div className="grid gap-4 border-t border-line pt-3 md:grid-cols-3">
          {fert.splits.map((split: any) => (
            <article key={split.stage}>
              <h3 className="text-sm font-medium text-ink">{split.stage}</h3>
              <p className="num mt-1 text-sm text-secondary">{Math.round(split.n_fraction * 100)}% N · {split.dat} DAT{split.calendar_date ? ` · ${split.calendar_date}` : ""}</p>
              <p className="mt-1 text-xs text-muted">{split.dat === 0 ? tx(lang, "Basal", "आधार") : gateText(data.scenario_gate, lang, "title")}</p>
            </article>
          ))}
        </div>
        <p className="mt-3 text-sm text-secondary">{gateText(data.urea_gate, lang, "advice")}</p>
        <p className="mt-1 text-sm text-muted">{gateText(data.scenario_gate, lang, "advice")}</p>
      </Panel>
    </div>
  );
}

function BagList({ title, lines }: { title: string; lines: any[] }) {
  return (
    <div>
      <h3 className="font-semibold">{title}</h3>
      <ul className="mt-1 space-y-1 text-secondary">
        {lines.map((line) => (
          <li key={line.product} className="flex justify-between gap-3">
            <span>{line.product}</span>
            <span className="num">{line.bags} × {line.bag_kg} kg</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
