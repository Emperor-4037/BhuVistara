"use client";

import { useQueries } from "@tanstack/react-query";
import { useMemo, useState } from "react";
import { apiGet, errorMessage } from "@/lib/api";
import type { Envelope, Indicator, Panel } from "@/lib/types";
import { GEO_OPTIONS } from "@/lib/format";
import { useIndicators, useIndicatorValues } from "@/lib/queries";
import { PanelCard } from "@/components/PanelCard";
import { ErrorNote, Loading, SourceFooter } from "@/components/shared";
import { useRole } from "@/lib/role";

const PANEL_IDS = ["lus_trend", "ror_map_linkage", "svamitva_stages", "field_audit", "rainfall_context", "state_comparison", "survey_progress", "india_land_context", "ap_crop_context"] as const;

const CSV_COLUMNS = [
  "indicator_id",
  "indicator_name",
  "definition",
  "unit",
  "geo_id",
  "period_label",
  "period_start",
  "period_end",
  "as_of_date",
  "as_of_basis",
  "value",
  "value_status",
  "note",
  "vintage_epoch",
  "source_id",
  "dataset_id",
] as const;

function csvCell(v: unknown): string {
  if (v === null || v === undefined) return "";
  const s = String(v);
  return /[",\n\r]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

export default function DashboardPage() {
  const [geoId, setGeoId] = useState("AP-S-28");
  const { detailed } = useRole();
  const panels = useQueries({
    queries: PANEL_IDS.map((id) => ({
      queryKey: ["panel", id, geoId],
      queryFn: () => apiGet<Panel>(`/dashboard/panels/${id}?geo_id=${geoId}`),
    })),
  });
  const indicators = useIndicators();

  return (
    <div className="space-y-8">
      <header className="space-y-2">
        <h1 className="text-2xl font-bold">Dashboard</h1>
        <p className="text-slate-800">
          Panels are built from indexed official and prototype indicators. Each indicator has a definition; each panel shows its
          as-of date and sources. Audit observations and confounder context are styled separately.
        </p>
        <label htmlFor="dash-geo" className="block font-semibold">
          Geography
        </label>
        <select id="dash-geo" value={geoId} onChange={(e) => setGeoId(e.target.value)} className="rounded border border-slate-500 bg-white px-2 py-2">
          {GEO_OPTIONS.map((g) => (
            <option key={g.geo_id} value={g.geo_id}>
              {g.name}
            </option>
          ))}
        </select>
      </header>

      <h2 className="text-xl font-semibold">Indicator panels</h2>
      <div className="grid gap-6 lg:grid-cols-2">
        {PANEL_IDS.map((id, i) => {
          const q = panels[i];
          if (q.isPending) return <Loading key={id} label={`Loading ${id}`} />;
          if (q.error) return <ErrorNote key={id} message={`${id}: ${errorMessage(q.error)}`} />;
          return q.data ? <PanelCard key={id} envelope={q.data as Envelope<Panel>} panelId={id} /> : null;
        })}
      </div>

      {detailed ? (
        <IndicatorTable indicators={indicators.data?.data.items ?? []} defaultGeo={geoId} />
      ) : (
        <p className="rounded border border-slate-300 bg-white p-3 text-slate-800">
          Raw indicator tables are hidden in the public view. Switch the view to Researcher or Official to see them.
        </p>
      )}
    </div>
  );
}

function IndicatorTable({ indicators, defaultGeo }: { indicators: Indicator[]; defaultGeo: string }) {
  const [indicatorId, setIndicatorId] = useState<string | undefined>(undefined);
  const active = indicatorId ?? indicators[0]?.indicator_id;
  const values = useIndicatorValues(active, defaultGeo);
  const payload = values.data?.data;
  const indicator = payload?.indicator;
  const rows = useMemo(() => payload?.values ?? [], [payload]);

  function downloadCsv() {
    if (!payload || !indicator) return;
    const meta = values.data?.meta;
    const header = [
      `# indicator: ${indicator.indicator_id}`,
      `# definition: ${indicator.definition}`,
      `# unit: ${indicator.unit}`,
      `# category: ${indicator.category}`,
      `# as_of: ${meta?.as_of ?? ""}`,
      `# sources: ${(meta?.sources ?? []).map((s) => s.source_id).join("; ")}`,
      `# licence: ${(meta?.sources ?? []).map((s) => `${s.source_id}=${s.licence ?? "to-verify"}`).join("; ")}`,
      `# not_comparable_with: ${(indicator.not_comparable_with ?? []).join("; ")}`,
      `# caveat: ${indicator.caveat ?? ""}`,
      `# Research demo, not legal advice.`,
    ];
    const lines = rows.map((r) =>
      [
        indicator.indicator_id,
        indicator.name,
        indicator.definition,
        indicator.unit,
        r.geo_id,
        r.period_label,
        r.period_start,
        r.period_end,
        r.as_of_date,
        r.as_of_basis,
        r.value,
        r.value_status,
        r.note,
        r.vintage_epoch,
        indicator.source_id,
        indicator.dataset_id,
      ]
        .map(csvCell)
        .join(","),
    );
    const csv = [...header, CSV_COLUMNS.join(","), ...lines].join("\r\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${indicator.indicator_id}_${defaultGeo}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <section aria-labelledby="table-title" className="space-y-3 rounded border border-slate-300 bg-white p-4">
      <h2 id="table-title" className="text-xl font-semibold">
        Indicator table
      </h2>
      <div className="flex flex-wrap items-end gap-3">
        <div>
          <label htmlFor="ind-select" className="block text-sm font-semibold">
            Indicator
          </label>
          <select
            id="ind-select"
            value={active ?? ""}
            onChange={(e) => setIndicatorId(e.target.value)}
            className="max-w-xs rounded border border-slate-500 bg-white p-2"
          >
            {indicators.map((i) => (
              <option key={i.indicator_id} value={i.indicator_id}>
                {i.name}
              </option>
            ))}
          </select>
        </div>
        <button
          type="button"
          onClick={downloadCsv}
          disabled={!payload}
          className="rounded bg-green-900 px-3 py-2 font-semibold text-white disabled:opacity-50"
        >
          Download CSV
        </button>
      </div>
      {values.isPending ? <Loading label="Loading values" /> : null}
      {values.error ? <ErrorNote message={errorMessage(values.error)} /> : null}
      {indicator ? <p className="text-sm text-slate-800">{indicator.definition} Unit: {indicator.unit}.</p> : null}
      {rows.length === 0 && payload ? <p>No values for this geography.</p> : null}
      {rows.length > 0 ? (
        <div className="relative overflow-x-auto">
          <table aria-label={`Indicator values for ${indicator?.name ?? ""}`} className="w-full min-w-[32rem] border-collapse text-sm">
            <thead>
              <tr className="border-b border-slate-400 text-left">
                <th scope="col" className="p-2">Geography</th>
                <th scope="col" className="p-2">Period</th>
                <th scope="col" className="p-2">Value</th>
                <th scope="col" className="p-2">Status</th>
                <th scope="col" className="p-2">As of</th>
                <th scope="col" className="p-2">Note</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={`${r.geo_id}-${r.period_label}`} className="border-b border-slate-200">
                  <td className="p-2">{r.geo_id}</td>
                  <td className="p-2">{r.period_label}</td>
                  <td className="p-2">{r.value === null ? "not reported" : r.value}</td>
                  <td className="p-2">{r.value_status}</td>
                  <td className="p-2">{r.as_of_date}</td>
                  <td className="p-2">{r.note ?? ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
      {values.data ? <SourceFooter meta={values.data.meta} /> : null}
    </section>
  );
}
