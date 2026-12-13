"use client";

import { useEffect, useState } from "react";
import { fetchSimulation, fetchTelemetry } from "@/lib/api";
import { drainVoice, loadPlot, pendingVoiceCount, savePlot } from "@/lib/offline";
import { sendVoice } from "@/lib/api";
import { tx } from "@/lib/format";
import { defaultPlot, type Lang, type Mode, type PlotInput, type ViewId } from "@/lib/types";
import { FertilizerView } from "./FertilizerView";
import { HarvestView } from "./HarvestView";
import { OverviewView } from "./OverviewView";
import { SimulatorBar } from "./SimulatorBar";
import { TopBar } from "./TopBar";
import { TopoView } from "./TopoView";
import { VoiceView } from "./VoiceView";
import { WeatherView } from "./WeatherView";

export function Workbench() {
  const [view, setView] = useState<ViewId>("overview");
  const [mode, setMode] = useState<Mode>("agronomist");
  const [lang, setLang] = useState<Lang>("en");
  const [plot, setPlot] = useState<PlotInput>(defaultPlot);
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState("");
  const [online, setOnline] = useState(true);
  const [queued, setQueued] = useState(0);
  const [telemetry, setTelemetry] = useState<any>(null);
  const [ready, setReady] = useState(false);
  const [kept, setKept] = useState<any>(null);

  useEffect(() => {
    loadPlot<PlotInput>()
      .then((saved) => {
        if (saved && typeof saved === "object") setPlot({ ...defaultPlot(), ...saved });
      })
      .catch(() => undefined)
      .finally(() => setReady(true));
  }, []);

  useEffect(() => {
    if (ready) savePlot(plot).catch(() => undefined);
  }, [plot, ready]);

  useEffect(() => {
    const update = () => setOnline(navigator.onLine);
    update();
    window.addEventListener("online", update);
    window.addEventListener("offline", update);
    pendingVoiceCount().then(setQueued).catch(() => undefined);
    return () => {
      window.removeEventListener("online", update);
      window.removeEventListener("offline", update);
    };
  }, []);

  useEffect(() => {
    if (!online) return;
    drainVoice(async (blob, text, language, saved) => {
      await sendVoice(blob.size ? blob : null, text, language, saved);
    })
      .then(() => pendingVoiceCount().then(setQueued))
      .catch(() => undefined);
  }, [online]);

  useEffect(() => {
    if (!ready) return;
    let cancelled = false;
    const handle = window.setTimeout(() => {
      fetchSimulation(plot)
        .then((payload) => {
          if (!cancelled) {
            setData(payload);
            setError("");
          }
        })
        .catch((err: Error) => {
          if (!cancelled) setError(err.message || "The agronomy API is not reachable.");
        });
      fetchTelemetry().then((payload) => {
        if (!cancelled) setTelemetry(payload);
      }).catch(() => undefined);
    }, 180);
    return () => {
      cancelled = true;
      window.clearTimeout(handle);
    };
  }, [plot, ready]);

  return (
    <div className={`field-stage relative min-h-screen text-[#1A1F1C] ${mode === "kisan" ? "kisan" : ""}`}>
      <TopBar
        mode={mode}
        lang={lang}
        view={view}
        onView={setView}
        onMode={(next) => {
          setMode(next);
          if (next === "kisan" && !["overview", "fertilizer", "voice"].includes(view)) setView("overview");
        }}
        onLang={setLang}
        online={online}
        queued={queued}
        telemetry={telemetry}
      />
      <div className="relative z-10">
        <main className="mx-auto min-w-0 max-w-[1180px] px-4 pb-16 lg:px-6">
          {mode === "agronomist" && view !== "overview" ? <SimulatorBar plot={plot} lang={lang} onChange={(patch) => setPlot((prev) => ({ ...prev, ...patch }))} /> : null}
          {!data && !error ? <p className="text-sm text-secondary">{tx(lang, "Loading the Dhanbad plot…", "धनबाद प्लॉट लोड हो रहा है…")}</p> : null}
          {error ? <p className="rounded-lg border border-[#FECACA] bg-[#FEF2F2] p-3 text-sm text-[#B91C1C]">{error}</p> : null}
          {data && view === "overview" ? (
            <OverviewView
              data={data}
              lang={lang}
              mode={mode}
              onPlot={(land) => setPlot((prev) => ({ ...prev, toposequence: land }))}
              onAreaHa={(hectares) => setPlot((prev) => ({ ...prev, area_unit: "hectare", area_value: hectares, laggi: null }))}
              onSpeak={() => setView("voice")}
              plot={plot}
              onChange={(patch) => setPlot((prev) => ({ ...prev, ...patch }))}
              onReset={() => setPlot(defaultPlot())}
              kept={kept}
              onKeep={() => setKept(data)}
              onClearKeep={() => setKept(null)}
            />
          ) : null}
          {data && view === "topo" ? (
            <TopoView
              data={data}
              lang={lang}
              mode={mode}
              onSelect={(patch) => setPlot((prev) => ({ ...prev, ...patch }))}
            />
          ) : null}
          {data && view === "weather" ? <WeatherView data={data} lang={lang} mode={mode} /> : null}
          {data && view === "fertilizer" ? (
            <FertilizerView
              data={data}
              lang={lang}
              mode={mode}
              onShc={(shc) => setPlot((prev) => ({ ...prev, shc, soil_ph: Number(shc.ph) || prev.soil_ph }))}
            />
          ) : null}
          {data && view === "harvest" ? <HarvestView data={data} lang={lang} mode={mode} /> : null}
          {view === "voice" ? <VoiceView lang={lang} mode={mode} plot={plot} online={online} /> : null}
        </main>
      </div>
    </div>
  );
}
