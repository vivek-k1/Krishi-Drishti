export type Lang = "en" | "hi";
export type Mode = "agronomist" | "kisan";
export type ViewId = "overview" | "topo" | "weather" | "fertilizer" | "harvest" | "voice";

export type PlotInput = {
  name: string;
  lat: number;
  lon: number;
  onset_delay_weeks: number;
  early_withdrawal: boolean;
  storm_probability: number;
  soil_ph: number;
  toposequence: "Tanr" | "Baid" | "Don";
  area_value: number;
  area_unit: string;
  laggi: string | null;
  region: string;
  awd: boolean;
  sowing_date: string | null;
  crop_override: string | null;
  mandi_price_per_qtl: number | null;
  shc?: Record<string, number | string>;
};

export const defaultPlot = (): PlotInput => ({
  name: "Baliapur, Dhanbad — 1.5 Acre Baid Plot",
  lat: 23.7957,
  lon: 86.4304,
  onset_delay_weeks: 0,
  early_withdrawal: false,
  storm_probability: 0.8,
  soil_ph: 5.2,
  toposequence: "Baid",
  area_value: 150,
  area_unit: "dismil",
  laggi: "6-haath",
  region: "dhanbad",
  awd: false,
  sowing_date: null,
  crop_override: null,
  mandi_price_per_qtl: null,
});
