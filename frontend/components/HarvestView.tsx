"use client";

import { useState } from "react";
import {
  Bar,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { axisTick, tipStyle } from "@/lib/chartTheme";
import { inr, num, tx } from "@/lib/format";
import type { Lang, Mode } from "@/lib/types";
import { Num, Panel } from "./ui";

export function HarvestView({ data, lang, mode }: { data: any; lang: Lang; mode: Mode }) {
  const [checks, setChecks] = useState<Record<string, boolean>>({});
  const harvest = data.harvest;
  const storm = Math.round(data.plot.storm_probability * 100);
  if (mode === "kisan") {
    return (
      <Panel title={tx(lang, "Harvest decision", "कटाई का निर्णय")}>
        <p className="text-lg font-semibold">{harvest.decision === "harvest_now" ? tx(lang, "Cut now", "अभी काटें") : tx(lang, "Wait", "रुकें")}</p>
        <p className="num mt-2 text-2xl">{inr(harvest.protected_inr)}</p>
        <p className="mt-2 text-sm text-secondary">{harvest.note || harvest.checklist[3]?.text}</p>
      </Panel>
    );
  }
  return (
    <div className="space-y-4">
      <Panel title={tx(lang, "Cut or wait", "काटें या रुकें")}>
        {harvest.curve?.length ? (
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={harvest.curve}>
              <CartesianGrid stroke="#E2E6DF" vertical={false} />
              <XAxis dataKey="p" tick={axisTick} unit="%" />
              <YAxis tick={axisTick} unit=" ₹" />
              <Tooltip contentStyle={tipStyle} />
              <ReferenceLine x={harvest.breakeven_pct} stroke="#B45309" label={{ value: `${harvest.breakeven_pct}%`, fill: "#B45309", fontSize: 11 }} />
              <ReferenceLine x={storm} stroke="#14452F" strokeDasharray="3 3" />
              <Line dataKey="ev_now" name="Harvest now" stroke="#14452F" dot={false} strokeWidth={2} />
              <Line dataKey="ev_wait" name="Wait" stroke="#B45309" dot={false} strokeWidth={2} />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
        ) : (
          <p className="text-sm text-secondary">{harvest.note}</p>
        )}
        {harvest.curve?.length ? (
        <p className="mt-2 text-sm">
          At {storm}% storm risk, now <Num>{inr(harvest.ev_now_inr)}</Num> versus wait <Num>{inr(harvest.ev_wait_inr)}</Num>.
          Protected <Num>{inr(harvest.protected_inr)}</Num> ({num(harvest.protected_pct, 1)}%). Breakeven <Num>{num(harvest.breakeven_pct, 1)}%</Num>.
          {" "}
          {harvest.worked_example
            ? tx(lang, "This is the worked 27 qtl × ₹2,441 example, not a weighed crop.", "यह 27 क्विंटल × ₹2,441 का उदाहरण है, तौला हुआ फसल नहीं।")
            : tx(lang, `Price source: ${harvest.price_source}. ₹${harvest.price_per_qtl}/qtl.`, `भाव स्रोत: ${harvest.price_source}। ₹${harvest.price_per_qtl}/क्विंटल।`)}
        </p>
        ) : null}
      </Panel>
      <Panel title={tx(lang, "Water balance", "जल संतुलन")}>
        {data.irrigation.series?.length ? (
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={data.irrigation.series}>
              <CartesianGrid stroke="#E2E6DF" vertical={false} />
              <XAxis dataKey="day" tick={axisTick} />
              <YAxis tick={axisTick} />
              <Tooltip contentStyle={tipStyle} />
              <Bar dataKey="pe_mm" name="Effective rain mm" fill="#8ED44A" />
              <Line dataKey="dr_mm" name="Depletion mm" stroke="#14452F" dot={false} strokeWidth={2} />
              <Line dataKey="raw_mm" name="RAW mm" stroke="#B45309" dot={false} strokeDasharray="5 4" />
              <Line dataKey="raw70_mm" name="70% RAW" stroke="#9A5B13" dot={false} strokeDasharray="2 3" />
              <Bar dataKey="irrigation_mm" name="Irrigation mm" fill="#15803D" />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
        ) : (
          <p className="text-sm text-secondary">{data.irrigation.kc_note}</p>
        )}
        <p className="mt-2 text-xs text-muted">
          {data.irrigation.series?.length ? (
            <>
          TAW <Num>{data.irrigation.taw_mm} mm</Num> · RAW <Num>{data.irrigation.raw_mm} mm</Num> · pauses <Num>{data.irrigation.pump_pauses}</Num>
          {data.irrigation.awd ? " · AWD on" : ""}
          {" · "}{data.irrigation.das_note}
            </>
          ) : null}
        </p>
      </Panel>
      <Panel title={tx(lang, "Crop stage", "फसल चरण")}>
        {data.phenology.series?.length ? (
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={data.phenology.series}>
              <CartesianGrid stroke="#E2E6DF" vertical={false} />
              <XAxis dataKey="day" tick={axisTick} />
              <YAxis yAxisId="gdd" tick={axisTick} />
              <YAxis yAxisId="idx" orientation="right" domain={[0, 1]} tick={axisTick} />
              <Tooltip contentStyle={tipStyle} />
              <Line yAxisId="gdd" dataKey="gdd_cum" name="GDD" stroke="#14452F" dot={false} />
              <Line yAxisId="idx" dataKey="ndvi" name="NDVI" stroke="#15803D" dot={false} />
              <Line yAxisId="idx" dataKey="ndre" name="NDRE" stroke="#1F7A32" dot={false} />
              <Line yAxisId="idx" dataKey="ndmi" name="NDMI" stroke="#5E6B63" dot={false} />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
        ) : (
          <p className="text-sm text-secondary">{data.phenology.satellite_note}</p>
        )}
        <p className="mt-2 text-xs text-muted">
          {data.phenology.series?.length ? (
            <>
          {tx(lang, "NDVI, NDRE, and NDMI are a kharif stage curve. No Sentinel scene is attached.", "NDVI, NDRE और NDMI खरीफ चरण वक्र हैं। कोई सैटेलाइट दृश्य नहीं जुड़ा।")}
          {" "}{data.phenology.satellite_note} Base {data.phenology.gdd_base_c}°C, cap {data.phenology.gdd_cap_c}°C.
          Window length <Num>{data.phenology.maturity_window_length}</Num> days.
          {" "}{data.phenology.sar_fallback ? data.phenology.sar_note : tx(lang, "Cloud cover is below the SAR flag. The curves stay the stage model either way.", "बादल SAR सीमा से नीचे हैं। वक्र फिर भी चरण मॉडल ही हैं।")}
            </>
          ) : null}
        </p>
      </Panel>
      <Panel title={tx(lang, "Checklist", "चेकलिस्ट")}>
        <ul className="space-y-2">
          {harvest.checklist.map((item: any) => (
            <li key={item.id}>
              <label className="flex min-h-12 items-start gap-3 text-sm">
                <input
                  type="checkbox"
                  className="mt-1 h-5 w-5 accent-pine"
                  checked={Boolean(checks[item.id])}
                  onChange={() => setChecks((prev) => ({ ...prev, [item.id]: !prev[item.id] }))}
                />
                <span>
                  <span className="text-xs text-muted">{item.phase}</span> {item.text}
                </span>
              </label>
            </li>
          ))}
        </ul>
      </Panel>
    </div>
  );
}
