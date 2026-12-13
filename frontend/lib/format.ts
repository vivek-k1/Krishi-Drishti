export function tx(lang: "en" | "hi", en: string, hi: string) {
  return lang === "hi" ? hi : en;
}

export function gateText(
  gate: { advice?: string; advice_hi?: string; title?: string; title_hi?: string } | null | undefined,
  lang: "en" | "hi",
  field: "advice" | "title",
) {
  if (!gate) return "";
  if (lang === "hi") {
    return (field === "advice" ? gate.advice_hi : gate.title_hi) || (field === "advice" ? gate.advice : gate.title) || "";
  }
  return (field === "advice" ? gate.advice : gate.title) || "";
}

export function inr(value: number | null | undefined) {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 0,
  }).format(value);
}

export function num(value: number | null | undefined, digits = 1) {
  if (value === null || value === undefined || Number.isNaN(value)) return "—";
  return new Intl.NumberFormat("en-IN", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  }).format(value);
}

export function pct(value: number | null | undefined, digits = 0) {
  if (value === null || value === undefined) return "—";
  const shown = value <= 1 ? value * 100 : value;
  return `${num(shown, digits)}%`;
}
