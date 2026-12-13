import { openDB } from "idb";

const DB = "krishidrishti";

function open() {
  return openDB(DB, 2, {
    upgrade(database) {
      if (!database.objectStoreNames.contains("voice")) database.createObjectStore("voice", { keyPath: "id" });
      if (!database.objectStoreNames.contains("plot")) database.createObjectStore("plot");
    },
  });
}

export async function queueVoice(blob: Blob, text: string, language: string, plot: unknown) {
  const db = await open();
  await db.put("voice", {
    id: crypto.randomUUID(),
    audio: blob,
    text,
    language,
    plot,
    created: Date.now(),
  });
}

export async function pendingVoiceCount() {
  const db = await open();
  return db.count("voice");
}

export async function drainVoice(sender: (blob: Blob, text: string, language: string, plot: unknown) => Promise<void>) {
  const db = await open();
  if (!db.objectStoreNames.contains("voice")) return;
  const rows = await db.getAll("voice");
  for (const row of rows) {
    await sender(row.audio, row.text, row.language, row.plot);
    await db.delete("voice", row.id);
  }
}

export async function savePlot(plot: unknown) {
  const db = await open();
  await db.put("plot", plot, "current");
}

export async function loadPlot<T>() {
  const db = await open();
  return (await db.get("plot", "current")) as T | undefined;
}
