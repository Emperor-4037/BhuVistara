"use client";

import { useQuery } from "@tanstack/react-query";
import { apiGet } from "@/lib/api";
import type { Envelope, FeatureCollection, Indicator, IndicatorValue } from "@/lib/types";

export function useBoundaries(level: "district" | "mandal") {
  return useQuery({
    queryKey: ["boundaries", level],
    queryFn: () => apiGet<FeatureCollection>(`/geo/boundaries?level=${level}`),
    staleTime: Infinity,
  });
}

export function useIndicators(mappable?: boolean) {
  const qs = mappable === undefined ? "" : `?mappable=${mappable}`;
  return useQuery({
    queryKey: ["indicators", mappable ?? "all"],
    queryFn: () => apiGet<{ items: Indicator[] }>(`/indicators${qs}`),
  });
}

export type IndicatorValuesPayload = { indicator: Indicator; values: IndicatorValue[] };

export function useIndicatorValues(indicatorId: string | undefined, geoId?: string) {
  const qs = geoId ? `?geo_id=${encodeURIComponent(geoId)}` : "";
  return useQuery({
    queryKey: ["indicator-values", indicatorId, geoId ?? "all"],
    queryFn: () => apiGet<IndicatorValuesPayload>(`/indicators/${encodeURIComponent(indicatorId ?? "")}/values${qs}`),
    enabled: !!indicatorId,
  }) as ReturnType<typeof useQuery<Envelope<IndicatorValuesPayload>>>;
}
