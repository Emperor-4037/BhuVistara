"use client";

import { useQuery } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import dynamic from "next/dynamic";
import { ApiError, apiGet, errorMessage } from "@/lib/api";
import type { Agreement, FeatureCollection, RelatedItem, WmsLayer, ZonalRow } from "@/lib/types";
import { useBoundaries, useIndicators, useIndicatorValues } from "@/lib/queries";
import { DistrictMap, type WmsSelection } from "@/components/map/DistrictMap";
import { CLASS_COLOURS } from "@/lib/colours";
import { SourceFooter, Warnings, Loading, ErrorNote, DefinitionTooltip } from "@/components/shared";
import { useRole } from "@/lib/role";

const PlotInner = dynamic(() => import("@/components/PlotInner"), {
  ssr: false,
  loading: () => <p role="status">Loading chart…</p>,
});

const ZONAL_YEARS_NOTE = "Satellite extraction covers the four focus districts only.";

export default function MapPage() {
  const [indicatorId, setIndicatorId] = useState<string | undefined>(undefined);
  const [period, setPeriod] = useState<string | undefined>(undefined);
  const [wmsId, setWmsId] = useState<string>("none");
  const [mandals, setMandals] = useState(false);
  const [geoId, setGeoId] = useState<string | undefined>(undefined);
  const { detailed } = useRole();

  const indicators = useIndicators(true);
  const activeIndicator = indicatorId ?? indicators.data?.data.items.find((i) => i.indicator_id === "lus_non_agri_share")?.indicator_id ?? indicators.data?.data.items[0]?.indicator_id;
  const values = useIndicatorValues(activeIndicator);

  const periods = useMemo(() => {
    const set = new Set<string>();
    for (const v of values.data?.data.values ?? []) {
      if (v.geo_id.startsWith("AP-D-") && /^\d{4}$/.test(v.period_label) && v.value !== null) set.add(v.period_label);
    }
    return Array.from(set).sort();
  }, [values.data]);
  const activePeriod = period && periods.includes(period) ? period : periods[periods.length - 1];

  const choropleth = useQuery({
    queryKey: ["choropleth", activeIndicator, activePeriod],
    queryFn: () => apiGet<FeatureCollection>(`/geo/choropleth?indicator_id=${activeIndicator}&period=${activePeriod}&method=quantile`),
    enabled: !!activeIndicator && !!activePeriod,
  });

  const boundaries = useBoundaries("district");
  const mandalBoundaries = useQuery({
    queryKey: ["boundaries", "mandal"],
    queryFn: () => apiGet<FeatureCollection>("/geo/boundaries?level=mandal"),
    enabled: mandals,
    staleTime: Infinity,
  });
  const layers = useQuery({ queryKey: ["geo-layers"], queryFn: () => apiGet<{ items: WmsLayer[] }>("/geo/layers") });

  const selectedLayer = layers.data?.data.items.find((l) => l.layer_id === wmsId) ?? null;
  const wms: WmsSelection = selectedLayer
    ? { wms_url: selectedLayer.wms_url, wms_layer: selectedLayer.wms_layer, attribution: `${selectedLayer.attribution}. ${selectedLayer.access_note}` }
    : null;

  const classByGeo = useMemo(() => {
    const out: Record<string, number | null | undefined> = {};
    for (const f of choropleth.data?.data.features ?? []) out[f.properties.geo_id] = f.properties.class;
    return out;
  }, [choropleth.data]);
  const colouredCount = Object.values(classByGeo).filter((c) => c !== null && c !== undefined).length;
  const legend = choropleth.data?.data.legend;

  const districtsWithNames = (boundaries.data?.data.features ?? []).map((f) => ({
    geo_id: f.properties.geo_id,
    name: f.properties.name,
  }));
  const selected = geoId ?? "AP-D-547";
  const selectedName = districtsWithNames.find((d) => d.geo_id === selected)?.name ?? selected;

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold">Map</h1>
        <p className="text-slate-800">
          District choropleth for mappable land-use indicators, using the 13 districts of the 2014 boundary vintage. Districts
          reorganised in 2022 are table-only and are not mapped.
        </p>
      </header>

      <section aria-label="Map controls" className="grid gap-3 rounded border border-slate-300 bg-white p-4 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <label htmlFor="ind" className="block text-sm font-semibold">
            Indicator
          </label>
          <select
            id="ind"
            className="mt-1 w-full rounded border border-slate-500 bg-white p-2"
            value={activeIndicator ?? ""}
            onChange={(e) => {
              setIndicatorId(e.target.value);
              setPeriod(undefined);
            }}
          >
            {(indicators.data?.data.items ?? []).map((i) => (
              <option key={i.indicator_id} value={i.indicator_id}>
                {i.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="period" className="block text-sm font-semibold">
            Period
          </label>
          <select id="period" className="mt-1 w-full rounded border border-slate-500 bg-white p-2" value={activePeriod ?? ""} onChange={(e) => setPeriod(e.target.value)}>
            {periods.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="wms" className="block text-sm font-semibold">
            Bhuvan layer (overlay)
          </label>
          <select id="wms" className="mt-1 w-full rounded border border-slate-500 bg-white p-2" value={wmsId} onChange={(e) => setWmsId(e.target.value)}>
            <option value="none">None</option>
            {(layers.data?.data.items ?? []).map((l) => (
              <option key={l.layer_id} value={l.layer_id}>
                {l.title ?? l.wms_layer}
              </option>
            ))}
          </select>
        </div>
        <div className="flex flex-col justify-end gap-2">
          <label className="flex items-center gap-2">
            <input type="checkbox" checked={mandals} onChange={(e) => setMandals(e.target.checked)} />
            Show mandal boundaries
          </label>
          <div>
            <label htmlFor="district" className="block text-sm font-semibold">
              Open district
            </label>
            <select
              id="district"
              aria-label="Open district details"
              className="mt-1 w-full rounded border border-slate-500 bg-white p-2"
              value={selected}
              onChange={(e) => setGeoId(e.target.value)}
            >
              {districtsWithNames.map((d) => (
                <option key={d.geo_id} value={d.geo_id}>
                  {d.name}
                </option>
              ))}
            </select>
          </div>
        </div>
      </section>

      {selectedLayer ? (
        <p className="text-sm text-slate-900">
          <strong>Layer:</strong> {selectedLayer.attribution}. {selectedLayer.access_note}
        </p>
      ) : null}

      {choropleth.error ? <ErrorNote message={errorMessage(choropleth.error)} /> : null}
      {boundaries.error ? <ErrorNote message={errorMessage(boundaries.error)} /> : null}
      {boundaries.data ? (
        <DistrictMap
          boundaries={mandals && mandalBoundaries.data ? mandalBoundaries.data.data : boundaries.data.data}
          selectedGeoId={selected}
          onSelect={setGeoId}
          classByGeo={mandals ? undefined : classByGeo}
          wms={wms}
          height={420}
          label="District map, choropleth of the selected indicator"
        />
      ) : (
        <Loading label="Loading district boundaries" />
      )}

      <p data-testid="choropleth-count" className="text-sm font-semibold">
        {choropleth.data ? `${colouredCount} of ${districtsWithNames.length} districts coloured` : "Choropleth loading"}
      </p>

      {legend && choropleth.data ? (
        <section aria-label="Legend" className="rounded border border-slate-300 bg-white p-3 text-sm">
          <p className="font-semibold">
            {choropleth.data.data.indicator?.name} {activePeriod} ({legend.unit}); {legend.method} classes
          </p>
          <ol className="mt-2 flex flex-wrap gap-2">
            {CLASS_COLOURS.map((c, i) => (
              <li key={c} className="flex items-center gap-2">
                <span aria-hidden="true" className="inline-block h-4 w-6 rounded border border-slate-700" style={{ background: c }} />
                <span>{binLabel(i, legend.breaks, legend.unit)}</span>
              </li>
            ))}
          </ol>
          <p className="mt-2 text-slate-800">
            Vintage {choropleth.data.data.vintage_epoch}. Values are land-use shares; they are not satellite land cover.
          </p>
        </section>
      ) : null}

      {choropleth.data ? <SourceFooter meta={choropleth.data.meta} /> : null}

      <DistrictDrawer geoId={selected} name={selectedName} detailed={detailed} />
      {mandals && mandalBoundaries.data ? <SourceFooter meta={mandalBoundaries.data.meta} /> : null}
    </div>
  );
}

function binLabel(i: number, breaks: number[], unit: string): string {
  const f = (v: number) => (unit === "share" ? v.toFixed(3) : v.toLocaleString("en-IN", { maximumFractionDigits: 1 }));
  if (breaks.length === 0) return "all";
  if (i === 0) return `below ${f(breaks[0])}`;
  if (i >= breaks.length) return `${f(breaks[breaks.length - 1])} and above`;
  return `${f(breaks[i - 1])} to ${f(breaks[i])}`;
}

function DistrictDrawer({ geoId, name, detailed }: { geoId: string; name: string; detailed: boolean }) {
  const [year, setYear] = useState<number | undefined>(undefined);
  const zonal = useQuery({
    queryKey: ["zonal", geoId],
    queryFn: () => apiGet<{ rows: ZonalRow[]; crosswalk_note: string }>(`/geo/lulc/zonal?geo_id=${geoId}`),
  });
  const agreement = useQuery({
    queryKey: ["agreement", geoId],
    queryFn: () => apiGet<Agreement>(`/geo/lulc/agreement?geo_id=${geoId}&year=2021`),
    retry: false,
  });
  const related = useQuery({
    queryKey: ["related-geo", geoId],
    queryFn: () => apiGet<{ items: RelatedItem[] }>(`/search/related?geo_id=${geoId}&k=5`),
  });

  const years = Array.from(new Set((zonal.data?.data.rows ?? []).map((r) => r.year))).sort();
  const activeYear = year && years.includes(year) ? year : years[years.length - 1];
  const rows = (zonal.data?.data.rows ?? []).filter((r) => r.year === activeYear);

  const agreementMissing = agreement.error instanceof ApiError && agreement.error.status === 404;

  return (
    <section aria-labelledby="drawer-title" className="space-y-4 rounded border border-slate-400 bg-white p-4" data-testid="district-drawer">
      <h2 id="drawer-title" className="text-xl font-semibold">
        {name}
      </h2>

      <div>
        <h3 className="text-lg font-semibold">
          Land cover (satellite) <span className="text-sm font-normal">Esri Impact Observatory 10 m classes, harmonised</span>
        </h3>
        {zonal.isPending ? <Loading label="Loading land cover" /> : null}
        {zonal.error ? <ErrorNote message={errorMessage(zonal.error)} /> : null}
        {zonal.data && rows.length === 0 ? (
          <p className="text-slate-800">No satellite land-cover extraction for this district. {ZONAL_YEARS_NOTE}</p>
        ) : null}
        {rows.length > 0 ? (
          <>
            <label htmlFor="zonal-year" className="block text-sm font-semibold">
              Year
            </label>
            <select id="zonal-year" className="mb-2 rounded border border-slate-500 bg-white p-1" value={activeYear} onChange={(e) => setYear(Number(e.target.value))}>
              {years.map((y) => (
                <option key={y} value={y}>
                  {y}
                </option>
              ))}
            </select>
            <div role="img" aria-label={`Land cover area by class for ${name}, ${activeYear}`}>
              <PlotInner
                data={[{ type: "bar", x: rows.map((r) => r.harmonised_class), y: rows.map((r) => r.area_sqkm), name: "land cover (satellite)", marker: { color: "#166534" } }]}
                layout={{ title: { text: `Land cover (satellite), ${activeYear}` }, yaxis: { title: { text: "area (km²)" } }, margin: { l: 56, r: 12, t: 40, b: 48 } }}
                height={260}
              />
            </div>
            <p className="mt-1 text-sm text-slate-800">{zonal.data?.data.crosswalk_note}</p>
          </>
        ) : null}
        {zonal.data ? <SourceFooter meta={zonal.data.meta} extra="Satellite classes are not directly comparable with DES land-use categories." /> : null}
      </div>

      <div aria-labelledby="quality-title" className="rounded border border-slate-400 bg-slate-50 p-3">
        <h3 id="quality-title" className="text-lg font-semibold">
          Map quality
        </h3>
        <p className="text-sm">
          <strong>Inter-product agreement, not field accuracy.</strong> Compares Esri land cover with ESA WorldCover 2021 at sampled
          points. Neither product is ground truth.
        </p>
        {agreement.isPending ? <Loading label="Loading agreement" /> : null}
        {agreementMissing ? <p className="mt-2 font-semibold">Not available for this district yet.</p> : null}
        {agreement.error && !agreementMissing ? <ErrorNote message={errorMessage(agreement.error)} /> : null}
        {agreement.data ? (
          <>
            <dl className="mt-2 grid grid-cols-2 gap-2 text-sm">
              <div>
                <dt className="font-semibold">Overall agreement</dt>
                <dd>{(agreement.data.data.overall_agreement * 100).toFixed(1)}%</dd>
              </div>
              <div>
                <dt className="font-semibold">Sample size</dt>
                <dd>{agreement.data.data.n_samples} points</dd>
              </div>
              <div>
                <dt className="font-semibold">
                  <DefinitionTooltip term="Quantity disagreement" definition="How much the total area per class differs between the two products. It is not an accuracy measure." />
                </dt>
                <dd>{(agreement.data.data.quantity_disagreement * 100).toFixed(1)}%</dd>
              </div>
              <div>
                <dt className="font-semibold">
                  <DefinitionTooltip term="Allocation disagreement" definition="The part of the remaining difference that comes from where each class is placed." />
                </dt>
                <dd>{(agreement.data.data.allocation_disagreement * 100).toFixed(1)}%</dd>
              </div>
            </dl>
            <Warnings warnings={agreement.data.guardrail.warnings} />
            <SourceFooter meta={agreement.data.meta} extra={`Reference is ground truth: ${agreement.data.data.reference_is_ground_truth ? "yes" : "no"}.`} />
          </>
        ) : null}
      </div>

      <div>
        <h3 className="text-lg font-semibold">Related documents</h3>
        {related.isPending ? <Loading label="Finding documents" /> : null}
        {related.error ? <ErrorNote message={errorMessage(related.error)} /> : null}
        <ul className="mt-2 space-y-2">
          {(related.data?.data.items ?? []).map((item) => (
            <li key={item.doc_id} className="rounded border border-slate-300 p-2 text-sm">
              <p className="font-semibold">{item.title}</p>
              {detailed ? <p className="text-slate-800">{item.reason}</p> : null}
            </li>
          ))}
        </ul>
        {related.data ? <SourceFooter meta={related.data.meta} /> : null}
      </div>
    </section>
  );
}
