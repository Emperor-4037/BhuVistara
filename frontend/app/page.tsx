"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { apiGet, apiPost, errorMessage } from "@/lib/api";
import type { Panel, RelatedItem, RunResult } from "@/lib/types";
import { FOCUS_DISTRICTS } from "@/lib/format";
import { GuardrailBanner, Warnings, SourceFooter, Loading, ErrorNote } from "@/components/shared";
import { PanelCard } from "@/components/PanelCard";
import { PlotlyFigure } from "@/components/PlotlyFigure";
import { DistrictMap } from "@/components/map/DistrictMap";
import { useBoundaries } from "@/lib/queries";

export default function OverviewPage() {
  const [geoId, setGeoId] = useState("AP-D-547");
  const districtName = FOCUS_DISTRICTS.find((d) => d.geo_id === geoId)?.name ?? geoId;

  const panel = useQuery({
    queryKey: ["panel", "lus_trend", geoId],
    queryFn: () => apiGet<Panel>(`/dashboard/panels/lus_trend?geo_id=${geoId}`),
  });

  const projection = useQuery({
    queryKey: ["overview-projection", geoId],
    queryFn: () =>
      apiPost<RunResult>("/projections/run", {
        geo_id: geoId,
        target_class: "non_agricultural_uses",
        horizon_end: 2028,
      }),
    retry: false,
  });

  const related = useQuery({
    queryKey: ["related", geoId],
    queryFn: () => apiGet<{ items: RelatedItem[] }>(`/search/related?geo_id=${geoId}&k=5`),
  });

  const boundaries = useBoundaries("district");

  return (
    <div className="space-y-6">
      <header className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Overview: {districtName}</h1>
          <p className="text-slate-800">Four panels for one focus district. Choose a district to change every panel.</p>
        </div>
        <div>
          <label htmlFor="overview-geo" className="block text-sm font-semibold">
            Focus district
          </label>
          <select
            id="overview-geo"
            value={geoId}
            onChange={(e) => setGeoId(e.target.value)}
            className="rounded border border-slate-500 bg-white px-2 py-2"
          >
            {FOCUS_DISTRICTS.map((d) => (
              <option key={d.geo_id} value={d.geo_id}>
                {d.name}
              </option>
            ))}
          </select>
        </div>
      </header>

      <div className="grid gap-6 md:grid-cols-2">
        <section aria-labelledby="ov-lus" data-testid="overview-panel-lus_trend" className="min-w-0">
          <h2 id="ov-lus" className="mb-2 text-lg font-semibold">
            Land-use shares over time
          </h2>
          {panel.isPending ? <Loading label="Loading land-use panel" /> : null}
          {panel.error ? <ErrorNote message={errorMessage(panel.error)} /> : null}
          {panel.data ? (
            <PanelCard envelope={panel.data} panelId="lus_trend" />
          ) : null}
        </section>

        <section aria-labelledby="ov-proj" data-testid="overview-panel-projection" className="min-w-0">
          <h2 id="ov-proj" className="mb-2 text-lg font-semibold">
            Projection to 2028: non-agricultural uses
          </h2>
          {projection.isPending ? <Loading label="Computing projection" /> : null}
          {projection.error ? <ErrorNote message={errorMessage(projection.error)} /> : null}
          {projection.data ? (
            <>
              <GuardrailBanner banner={projection.data.guardrail.banner} label="Projection notice" />
              <PlotlyFigure
                figure={projection.data.data.figure}
                label={`Projection chart for ${districtName}, non-agricultural uses`}
                height={300}
              />
              <Warnings warnings={projection.data.guardrail.warnings} />
              <SourceFooter meta={projection.data.meta} />
            </>
          ) : null}
        </section>

        <section aria-labelledby="ov-map" data-testid="overview-panel-map" className="min-w-0">
          <h2 id="ov-map" className="mb-2 text-lg font-semibold">
            Location
          </h2>
          {boundaries.data ? (
            <DistrictMap boundaries={boundaries.data.data} selectedGeoId={geoId} onSelect={setGeoId} height={260} />
          ) : (
            <Loading label="Loading map" />
          )}
          {boundaries.data ? <SourceFooter meta={boundaries.data.meta} /> : null}
        </section>

        <section aria-labelledby="ov-docs" data-testid="overview-panel-related" className="min-w-0">
          <h2 id="ov-docs" className="mb-2 text-lg font-semibold">
            Related documents
          </h2>
          {related.isPending ? <Loading label="Finding related documents" /> : null}
          {related.error ? <ErrorNote message={errorMessage(related.error)} /> : null}
          {related.data ? (
            <>
              <ul className="space-y-2">
                {related.data.data.items.map((item) => (
                  <li key={item.doc_id} className="rounded border border-slate-300 bg-white p-3">
                    <p className="font-semibold">{item.title}</p>
                    <p className="text-sm text-slate-800">{item.reason}</p>
                  </li>
                ))}
              </ul>
              <SourceFooter meta={related.data.meta} />
            </>
          ) : null}
        </section>
      </div>
    </div>
  );
}
