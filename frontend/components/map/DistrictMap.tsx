"use client";

import dynamic from "next/dynamic";
import type { FeatureCollection } from "@/lib/types";

const MapInner = dynamic(() => import("./MapInner"), {
  ssr: false,
  loading: () => <p role="status" className="py-8 text-slate-800">Loading map…</p>,
});

export type WmsSelection = { wms_url: string; wms_layer: string; attribution: string } | null;

export function DistrictMap(props: {
  boundaries: FeatureCollection;
  selectedGeoId?: string;
  onSelect?: (geoId: string) => void;
  classByGeo?: Record<string, number | null | undefined>;
  height?: number;
  wms?: WmsSelection;
  label?: string;
}) {
  return <MapInner {...props} />;
}
