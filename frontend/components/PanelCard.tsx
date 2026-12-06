"use client";

import type { Envelope, Panel } from "@/lib/types";
import { DefinitionTooltip, SourceFooter, Warnings } from "@/components/shared";
import { PlotlyFigure } from "@/components/PlotlyFigure";

const BADGE: Record<string, { text: string; className: string }> = {
  field_audit: { text: "Audit observations: not statistical estimates", className: "border-amber-800 bg-amber-100 text-amber-950" },
  rainfall_context: { text: "Confounder context: not a causal control", className: "border-sky-800 bg-sky-100 text-sky-950" },
  india_land_context: { text: "National context: not comparable with DES land use", className: "border-sky-800 bg-sky-100 text-sky-950" },
  ap_crop_context: { text: "Context only: 1966 district boundaries, ends 2017", className: "border-sky-800 bg-sky-100 text-sky-950" },
  lus_trend: { text: "Administrative land use (DES), not satellite land cover", className: "border-green-900 bg-green-100 text-green-950" },
};

export function PanelCard({ envelope, panelId }: { envelope: Envelope<Panel>; panelId?: string }) {
  const panel = envelope.data;
  const id = panelId ?? panel.panel_id;
  const badge = BADGE[id];
  const isAudit = id === "field_audit";
  return (
    <article
      className={`min-w-0 rounded border bg-white p-4 ${isAudit ? "border-dashed border-amber-800" : "border-slate-300"}`}
      aria-label={panel.title}
      data-testid={`panel-${id}`}
    >
      <h3 className="text-lg font-semibold">{panel.title}</h3>
      {badge ? <p className={`my-2 inline-block rounded border px-2 py-1 text-sm font-medium ${badge.className}`}>{badge.text}</p> : null}
      <PlotlyFigure figure={panel.figure} label={`${panel.title} chart`} />
      <div className="mt-2">
        <p className="mb-1 text-sm font-semibold">Indicators (hover or press to read the definition)</p>
        <ul className="flex flex-wrap gap-2">
          {panel.indicators.map((ind) => (
            <li key={ind.indicator_id}>
              <DefinitionTooltip term={ind.name} definition={`${ind.definition} Unit: ${ind.unit}.${ind.caveat ? ` Caveat: ${ind.caveat}` : ""}`} />
            </li>
          ))}
        </ul>
      </div>
      {panel.notes && panel.notes.length > 0 ? (
        <ul className="mt-2 list-disc pl-5 text-sm text-slate-800">
          {panel.notes.map((n) => (
            <li key={n}>{n}</li>
          ))}
        </ul>
      ) : null}
      {panel.gap_refs && panel.gap_refs.length > 0 ? (
        <p className="mt-2 text-sm text-slate-800">Known data gaps: {panel.gap_refs.join(", ")}</p>
      ) : null}
      <Warnings warnings={envelope.guardrail.warnings} />
      <SourceFooter meta={envelope.meta} />
    </article>
  );
}
