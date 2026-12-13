"use client";

import { useEffect, useRef, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { askCopilot, fetchEconomics, sendVoice } from "@/lib/api";
import { axisTick, tipStyle } from "@/lib/chartTheme";
import { tx } from "@/lib/format";
import { pendingVoiceCount, queueVoice } from "@/lib/offline";
import type { Lang, Mode, PlotInput } from "@/lib/types";
import { Num, Panel } from "./ui";

const prompts = [
  "Tanr khet mein 4 kattha ke liye DAP ya SSP dalein? Kal barish hogi kya?",
  "Baid dhan ab kaatein ya tirpal ka intezaar?",
  "Jhulsa dikh raha hai, monocrotophos dalein kya?",
];

export function VoiceView({
  lang,
  mode,
  plot,
  online,
}: {
  lang: Lang;
  mode: Mode;
  plot: PlotInput;
  online: boolean;
}) {
  const [trace, setTrace] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [queued, setQueued] = useState(0);
  const [consent, setConsent] = useState(false);
  const [chars, setChars] = useState(350);
  const [cdn, setCdn] = useState(0);
  const [econ, setEcon] = useState<any>(null);
  const rec = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);

  useEffect(() => {
    pendingVoiceCount().then(setQueued).catch(() => setQueued(0));
  }, [trace, online]);

  useEffect(() => {
    fetchEconomics(chars, cdn / 100).then(setEcon).catch(() => setEcon(null));
  }, [chars, cdn]);

  async function runText(text: string) {
    setBusy(true);
    try {
      if (!online) {
        await queueVoice(new Blob(), text, lang, plot);
        setTrace({ transcript: text, lexicon: [], tool_calls: [], reply: tx(lang, "Queued offline.", "ऑफलाइन कतार में।"), characters: 0 });
        return;
      }
      setTrace(await askCopilot(text, lang, plot));
    } finally {
      setBusy(false);
    }
  }

  async function toggleMic() {
    if (!consent) return;
    if (rec.current && rec.current.state === "recording") {
      rec.current.stop();
      return;
    }
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const mime = MediaRecorder.isTypeSupported("audio/webm;codecs=opus") ? "audio/webm;codecs=opus" : "audio/webm";
    const recorder = new MediaRecorder(stream, { mimeType: mime, audioBitsPerSecond: 12000 });
    chunks.current = [];
    recorder.ondataavailable = (event) => {
      if (event.data.size) chunks.current.push(event.data);
    };
    recorder.onstop = async () => {
      stream.getTracks().forEach((track) => track.stop());
      const blob = new Blob(chunks.current, { type: mime });
      setBusy(true);
      try {
        if (!navigator.onLine) {
          await queueVoice(blob, "", lang, plot);
          setQueued(await pendingVoiceCount());
          return;
        }
        setTrace(await sendVoice(blob, "", lang, plot));
      } finally {
        setBusy(false);
      }
    };
    rec.current = recorder;
    recorder.start();
    setTrace((prev: any) => ({ ...(prev || {}), recording: true }));
  }

  const rows = (econ?.rows || []).map((row: any) => ({
    scale: row.scale,
    Voice: row.voice,
    WhatsApp: row.whatsapp,
    Claude: row.claude,
    Infra: row.infra,
  }));

  return (
    <div className="space-y-4">
      <Panel title={tx(lang, "Ask", "पूछें")}>
        {consent ? (
          <button type="button" onClick={toggleMic} className="min-h-12 min-w-12 rounded-md bg-pine px-5 text-white hover:bg-pineink">
            {tx(lang, "Tap to speak", "बोलने के लिए टैप करें")}
          </button>
        ) : (
          <div className="rounded-lg border border-line bg-elevated p-3 text-sm">
            <p>
              {tx(
                lang,
                "The microphone sends audio to this machine. If Sarvam is configured, speech is transcribed there. Agronomic numbers stay in the Python engines. Nothing is stored as a voice profile.",
                "माइक्रोफ़ोन की आवाज़ इसी मशीन पर जाती है। सर्वम चालू हो तो वाणी वहीं लिखी जाती है। खाद और रुपये का हिसाब पायथन में रहता है। आवाज़ की प्रोफ़ाइल नहीं बनती।",
              )}
            </p>
            <button type="button" className="mt-3 min-h-12 rounded-md bg-pine px-4 text-white" onClick={() => setConsent(true)}>
              {tx(lang, "I agree. Open the microphone.", "मैं सहमत हूँ। माइक्रोफ़ोन खोलें।")}
            </button>
          </div>
        )}
        <span className="ml-3 text-xs text-muted">Opus/WebM 12 kbps · {queued} offline</span>
        <div className="mt-3 flex flex-wrap gap-2">
          {prompts.slice(0, mode === "kisan" ? 1 : 3).map((prompt) => (
            <button key={prompt} type="button" disabled={busy} onClick={() => runText(prompt)} className="min-h-12 rounded-md border border-line px-3 text-left text-sm">
              {prompt}
            </button>
          ))}
        </div>
        {trace ? (
          <div className="mt-4 grid gap-3 lg:grid-cols-3">
            <Stage n="1" title={tx(lang, "Transcript and lexicon", "लिपि और शब्द")}>
              <p>{trace.transcript || trace.asr}</p>
              <ul className="mt-2 text-xs text-muted">
                {(trace.lexicon || []).map((row: any) => (
                  <li key={row.term}>{row.term} → {row.canonical}</li>
                ))}
              </ul>
            </Stage>
            <Stage n="2" title={tx(lang, "Engines", "इंजन")}>
              <ul className="space-y-2 text-xs">
                {(trace.tool_calls || []).map((call: any) => (
                  <li key={call.name}>
                    <div className="font-semibold">{call.name}</div>
                    <pre className="num mt-1 whitespace-pre-wrap text-[11px] text-secondary">{JSON.stringify(call.output, null, 0).slice(0, 280)}</pre>
                  </li>
                ))}
              </ul>
            </Stage>
            <Stage n="3" title={tx(lang, "Spoken reply", "बोला गया उत्तर")}>
              <p>{trace.reply}</p>
              <p className="num mt-2 text-xs text-muted">{trace.characters || trace.reply?.length || 0} / 350</p>
              {trace.audio_base64 ? <audio className="mt-2 w-full" controls src={`data:audio/wav;base64,${trace.audio_base64}`} /> : null}
            </Stage>
          </div>
        ) : null}
      </Panel>
      {mode === "agronomist" ? (
        <details className="rounded-lg border border-line bg-white p-4">
          <summary className="cursor-pointer text-sm font-semibold text-ink">
            {tx(lang, "Season cost model", "मौसम लागत")}
          </summary>
          <p className="mt-2 text-xs text-muted">
            {tx(lang, "WhatsApp is a line in this model. The app does not send WhatsApp messages.", "इस मॉडल में व्हाट्सऐप एक पंक्ति है। ऐप व्हाट्सऐप संदेश नहीं भेजता।")}
          </p>
          <div className="mt-3">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={rows}>
                <CartesianGrid stroke="#E2E6DF" vertical={false} />
                <XAxis dataKey="scale" tick={axisTick} />
                <YAxis tick={axisTick} />
                <Tooltip contentStyle={tipStyle} />
                <Legend />
                <Bar dataKey="Voice" stackId="a" fill="#14452F" />
                <Bar dataKey="WhatsApp" stackId="a" fill="#9A5B13" />
                <Bar dataKey="Claude" stackId="a" fill="#1D4ED8" />
                <Bar dataKey="Infra" stackId="a" fill="#64726A" />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-3 grid gap-3 md:grid-cols-2">
            <label className="text-xs text-secondary">
              Spoken characters <Num>{chars}</Num>
              <input type="range" min={120} max={350} value={chars} onChange={(event) => setChars(Number(event.target.value))} />
            </label>
            <label className="text-xs text-secondary">
              Audio CDN cache <Num>{cdn}%</Num>
              <input type="range" min={0} max={90} value={cdn} onChange={(event) => setCdn(Number(event.target.value))} />
            </label>
          </div>
          <p className="mt-2 text-sm">
            State scale <Num>₹{econ?.state_total ?? "—"}</Num> / farmer / season.
            {econ?.below_15 ? " Below ₹15." : " Reference at 350 characters and no CDN cache is ₹21.79."}
          </p>
          <p className="mt-1 text-xs text-muted">{econ?.formula}</p>
          </div>
        </details>
      ) : null}
    </div>
  );
}

function Stage({ n, title, children }: { n: string; title: string; children: React.ReactNode }) {
  return (
    <article className="border-t border-line pt-3">
      <h3 className="text-xs text-muted">{n} · {title}</h3>
      <div className="mt-2 text-sm text-ink">{children}</div>
    </article>
  );
}
