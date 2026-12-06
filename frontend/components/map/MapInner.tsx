"use client";

import "leaflet/dist/leaflet.css";
import L from "leaflet";
import { MapContainer, GeoJSON, WMSTileLayer, useMap } from "react-leaflet";
import { useEffect, useMemo } from "react";
import type { FeatureCollection } from "@/lib/types";
import type { WmsSelection } from "./DistrictMap";

import { CLASS_COLOURS } from "@/lib/colours";

type Props = {
  boundaries: FeatureCollection;
  selectedGeoId?: string;
  onSelect?: (geoId: string) => void;
  classByGeo?: Record<string, number | null | undefined>;
  height?: number;
  wms?: WmsSelection;
  label?: string;
};

function FitBounds({ data }: { data: FeatureCollection }) {
  const map = useMap();
  useEffect(() => {
    const layer = L.geoJSON(data as never);
    const bounds = layer.getBounds();
    if (bounds.isValid()) map.fitBounds(bounds, { padding: [8, 8] });
  }, [data, map]);
  return null;
}

export default function MapInner({ boundaries, selectedGeoId, onSelect, classByGeo, height = 420, wms, label }: Props) {
  const styleKey = useMemo(
    () => `${selectedGeoId ?? ""}|${JSON.stringify(classByGeo ?? {})}`,
    [selectedGeoId, classByGeo],
  );
  return (
    <div className="w-full overflow-hidden rounded border border-slate-400" style={{ height }} role="application" aria-label={label ?? "Map of districts"}>
      <MapContainer center={[15.9, 79.7]} zoom={6} scrollWheelZoom={false} style={{ height: "100%", width: "100%" }}>
        <FitBounds data={boundaries} />
        {wms ? (
          <WMSTileLayer url={wms.wms_url} layers={wms.wms_layer} format="image/png" transparent attribution={wms.attribution} opacity={0.75} />
        ) : null}
        <GeoJSON
          key={styleKey}
          data={boundaries as never}
          style={(feature) => {
            const geo = String(feature?.properties?.geo_id ?? "");
            const cls = classByGeo?.[geo];
            const selected = geo === selectedGeoId;
            return {
              color: selected ? "#111827" : "#334155",
              weight: selected ? 3 : 1,
              fillColor: cls === null || cls === undefined ? "#e2e8f0" : CLASS_COLOURS[cls],
              fillOpacity: wms ? 0.45 : 0.85,
            };
          }}
          onEachFeature={(feature, layer) => {
            const geo = String(feature.properties?.geo_id ?? "");
            const name = String(feature.properties?.name ?? geo);
            layer.bindTooltip(name);
            if (onSelect && geo) {
              layer.on("click", () => onSelect(geo));
            }
          }}
        />
      </MapContainer>
    </div>
  );
}
