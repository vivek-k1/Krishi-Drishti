"use client";

import { cellToBoundary, gridDisk, latLngToCell } from "h3-js";
import { useEffect, useRef, useState } from "react";
import "maplibre-gl/dist/maplibre-gl.css";
import { Num } from "./ui";

type LngLat = [number, number];

const PLOTS = [
  { name: "Tanr sample", land: "Tanr", ring: ring(23.752, 86.455, 0.012, 0.008) },
  { name: "Baid · Baliapur", land: "Baid", ring: ring(23.728, 86.512, 0.014, 0.01) },
  { name: "Don sample", land: "Don", ring: ring(23.712, 86.534, 0.012, 0.009) },
];

function ring(lat: number, lon: number, dLat: number, dLon: number): LngLat[] {
  return [
    [lon - dLon, lat - dLat],
    [lon + dLon, lat - dLat],
    [lon + dLon, lat + dLat],
    [lon - dLon, lat + dLat],
    [lon - dLon, lat - dLat],
  ];
}

function areaSqm(points: LngLat[]) {
  if (points.length < 3) return 0;
  const lat0 = (points[0][1] * Math.PI) / 180;
  const mLat = 111132;
  const mLon = 111320 * Math.cos(lat0);
  const xy = points.map(([lon, lat]) => [lon * mLon, lat * mLat]);
  let sum = 0;
  for (let i = 0; i < xy.length; i++) {
    const [x1, y1] = xy[i];
    const [x2, y2] = xy[(i + 1) % xy.length];
    sum += x1 * y2 - x2 * y1;
  }
  return Math.abs(sum) / 2;
}

export function FieldMap({
  showGrid,
  onPlot,
  onArea,
  mapClass = "h-[420px]",
}: {
  showGrid: boolean;
  onPlot: (land: "Tanr" | "Baid" | "Don") => void;
  onArea: (sqm: number) => void;
  mapClass?: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const mapRef = useRef<any>(null);
  const points = useRef<LngLat[]>([]);
  const onPlotRef = useRef(onPlot);
  const onAreaRef = useRef(onArea);
  onPlotRef.current = onPlot;
  onAreaRef.current = onArea;
  const [readout, setReadout] = useState<string>("Click the map to drop vertices. Double-click to close the field.");

  useEffect(() => {
    const container = ref.current;
    if (!container) return;
    let map: any;
    let cancelled = false;
    (async () => {
      try {
        const loaded = await import("maplibre-gl");
        const maplibregl = loaded.Map ? loaded : (loaded as { default?: typeof loaded }).default;
        if (!maplibregl?.Map) {
          throw new Error("MapLibre did not export Map.");
        }
        if (typeof maplibregl.setWorkerUrl === "function") {
          maplibregl.setWorkerUrl("/maplibre/maplibre-gl-worker.mjs");
        }
        if (cancelled || !container.isConnected) return;
        map = new maplibregl.Map({
          container,
          style: "https://tiles.openfreemap.org/styles/liberty",
          center: [86.48, 23.75],
          zoom: 10.6,
          fadeDuration: 0,
        });
        mapRef.current = map;
        map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
        map.on("error", (event: { error?: Error }) => {
          if (!cancelled) setReadout(event.error?.message || "The map could not load tiles.");
        });
        map.on("load", () => {
          if (cancelled) return;
          map.resize();
        const cell = latLngToCell(23.7957, 86.4304, 6);
        const cells = gridDisk(cell, 2);
        map.addSource("h3", {
          type: "geojson",
          data: {
            type: "FeatureCollection",
            features: cells.map((id) => ({
              type: "Feature",
              properties: { id },
              geometry: {
                type: "Polygon",
                coordinates: [cellToBoundary(id, true).concat([cellToBoundary(id, true)[0]])],
              },
            })),
          },
        });
        map.addLayer({
          id: "h3-line",
          type: "line",
          source: "h3",
          paint: { "line-color": "#1D4ED8", "line-width": 1.2, "line-opacity": 0.85 },
        });
        map.addSource("plots", {
          type: "geojson",
          data: {
            type: "FeatureCollection",
            features: PLOTS.map((plot) => ({
              type: "Feature",
              properties: { name: plot.name, land: plot.land },
              geometry: { type: "Polygon", coordinates: [plot.ring] },
            })),
          },
        });
        map.addLayer({
          id: "plots-fill",
          type: "fill",
          source: "plots",
          paint: { "fill-color": "#9A5B13", "fill-opacity": 0.28 },
        });
        map.addLayer({
          id: "plots-line",
          type: "line",
          source: "plots",
          paint: { "line-color": "#14452F", "line-width": 1.5 },
        });
        map.addSource("draft", { type: "geojson", data: emptyCollection() });
        map.addLayer({
          id: "draft-fill",
          type: "fill",
          source: "draft",
          paint: { "fill-color": "#14452F", "fill-opacity": 0.2 },
        });
        map.addLayer({
          id: "draft-line",
          type: "line",
          source: "draft",
          paint: { "line-color": "#14452F", "line-width": 2 },
        });
        map.on("click", "plots-fill", (event: any) => {
          const land = event.features?.[0]?.properties?.land;
          if (land === "Tanr" || land === "Baid" || land === "Don") onPlotRef.current(land);
        });
      });
      map.on("click", (event: any) => {
        if (map.isStyleLoaded?.() && map.getLayer("plots-fill")) {
          const features = map.queryRenderedFeatures(event.point, { layers: ["plots-fill"] });
          if (features.length) return;
        }
        points.current = [...points.current, [event.lngLat.lng, event.lngLat.lat]];
        const sqm = areaSqm(points.current);
        drawDraft(map, points.current);
        onAreaRef.current(sqm);
        setReadout(formatArea(sqm, points.current.length));
      });
      map.on("dblclick", (event: any) => {
        event.preventDefault();
        if (points.current.length >= 3) {
          const closed = [...points.current, points.current[0]];
          const sqm = areaSqm(points.current);
          drawDraft(map, closed);
          onAreaRef.current(sqm);
          setReadout(formatArea(sqm, points.current.length));
        }
      });
      } catch (err) {
        if (!cancelled) setReadout(err instanceof Error ? err.message : "The map failed to start.");
      }
    })();
    return () => {
      cancelled = true;
      map?.remove();
      if (mapRef.current === map) mapRef.current = null;
    };
  }, []);

  useEffect(() => {
    const map = mapRef.current;
    if (!map?.getLayer?.("h3-line")) return;
    map.setLayoutProperty("h3-line", "visibility", showGrid ? "visible" : "none");
  }, [showGrid]);

  return (
    <div className="map-shell overflow-hidden border-t border-line">
      <div ref={ref} className={`relative w-full ${mapClass}`} />
      <div className="flex items-center justify-between gap-3 border-t border-line bg-white px-3 py-2 text-xs text-secondary">
        <span>{readout}</span>
        <button
          type="button"
          className="h-8 rounded-md px-2 text-secondary hover:text-ink"
          onClick={() => {
            points.current = [];
            if (mapRef.current?.getSource?.("draft")) {
              mapRef.current.getSource("draft").setData(emptyCollection());
            }
            setReadout("Vertices cleared.");
            onAreaRef.current(0);
          }}
        >
          Clear pin
        </button>
      </div>
    </div>
  );
}

function emptyCollection() {
  return { type: "FeatureCollection", features: [] };
}

function drawDraft(map: any, pts: LngLat[]) {
  const source = map.getSource("draft");
  if (!source) return;
  source.setData({
    type: "FeatureCollection",
    features: pts.length >= 3 ? [{ type: "Feature", properties: {}, geometry: { type: "Polygon", coordinates: [pts] } }] : [],
  });
}

function formatArea(sqm: number, vertices: number) {
  if (vertices < 3) return `${vertices} point${vertices === 1 ? "" : "s"} dropped. Add at least 3.`;
  const ha = sqm / 10000;
  const acres = ha / 0.40468564224;
  const dismil = acres / 0.01;
  const kattha6 = (acres * 43560) / 1620;
  return `${vertices} vertices · ${ha.toFixed(3)} ha · ${acres.toFixed(2)} acre · ${dismil.toFixed(0)} dismil · ${kattha6.toFixed(1)} kattha (6-haath)`;
}

export function AreaReadout({ sqm }: { sqm: number }) {
  if (sqm <= 0) return null;
  const ha = sqm / 10000;
  const acres = ha / 0.40468564224;
  return (
    <p className="mt-2 text-sm text-secondary">
      Drawn field <Num>{ha.toFixed(3)} ha</Num> · <Num>{acres.toFixed(2)} acre</Num>
    </p>
  );
}
