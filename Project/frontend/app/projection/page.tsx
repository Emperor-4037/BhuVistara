"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { ApiError, apiGet, apiPost, errorMessage } from "@/lib/api";
import type { Envelope, ProjectionModel, RunResult } from "@/lib/types";
import { GEO_OPTIONS, TARGET_CLASSES, TARGET_LABELS } from "@/lib/format";
import { PlotlyFigure } from "@/components/PlotlyFigure";
import { DefinitionTooltip, ErrorNote, GuardrailBanner, Loading, SourceFooter, Warnings } from "@/components/shared";

const HORIZONS = [2024, 2025, 2026, 2027, 2028, 2029, 2030];
const SHIFT_FROM = ["net_area_sown", "fallow_total", "other"] as const;

export default function ProjectionPage() {
  const [geoId, setGeoId] = useState("AP-D-547");
  const [target, setTarget] = useState<(typeof TARGET_CLASSES)[number]>("non_agricultural_uses");
  const [modelId, setModelId] = useState<string>("");
  const [horizon, setHorizon] = useState(2028);
  const [shift, setShift] = useState(0);
  const [shiftFrom, setShiftFrom] = useState<(typeof SHIFT_FROM)[number]>("net_area_sown");

  const models = useQuery({ queryKey: ["projection-models"], queryFn: () => apiGet<{ items: ProjectionModel[] }>("/projections/models") });

  const shiftOptions = SHIFT_FROM.filter((c) => c !== target);
  const effectiveShiftFrom = shiftOptions.includes(shiftFrom) ? shiftFrom : shiftOptions[0];

  const run = useQuery({
    queryKey: ["projection-run", geoId, target, horizon, modelId, shift, effectiveShiftFrom],
    queryFn: () => {
      const req: Record<string, unknown> = { geo_id: geoId, target_class: target, horizon_end: horizon };
      if (modelId) req.model_id = modelId;
      if (shift !== 0) req.scenario = { annual_shift_pp: shift, shift_from: effectiveShiftFrom };
      return apiPost<RunResult>("/projections/run", req);
    },
    retry: false,
  });

  const errorBanner = run.error instanceof ApiError ? run.error.body?.guardrail?.banner ?? null : null;
  const result: Envelope<RunResult> | undefined = run.data;
  const banner = result?.guardrail.banner ?? errorBanner;
  const geoName = GEO_OPTIONS.find((g) => g.geo_id === geoId)?.name ?? geoId;
  const modelName = models.data?.data.items.find((m) => m.model_id === result?.data.model_id)?.name ?? result?.data.model_id;

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-2xl font-bold">Projection</h1>
        <p className="text-slate-800">
          A trend-based estimate of one land-use share, optionally with a scenario shift. It is not a forecast of what will
          happen, and it does not explain causes.
        </p>
      </header>

      <form aria-label="Projection controls" className="grid gap-4 rounded border border-slate-300 bg-white p-4 sm:grid-cols-2 lg:grid-cols-3" onSubmit={(e) => e.preventDefault()}>
        <div>
          <label htmlFor="p-geo" className="block font-semibold">
            Geography
          </label>
          <select id="p-geo" className="mt-1 w-full rounded border border-slate-500 bg-white p-2" value={geoId} onChange={(e) => setGeoId(e.target.value)}>
            {GEO_OPTIONS.map((g) => (
              <option key={g.geo_id} value={g.geo_id}>
                {g.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="p-target" className="block font-semibold">
            Land-use class
          </label>
          <select id="p-target" className="mt-1 w-full rounded border border-slate-500 bg-white p-2" value={target} onChange={(e) => setTarget(e.target.value as (typeof TARGET_CLASSES)[number])}>
            {TARGET_CLASSES.map((t) => (
              <option key={t} value={t}>
                {TARGET_LABELS[t]}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="p-model" className="block font-semibold">
            Model
          </label>
          <select id="p-model" className="mt-1 w-full rounded border border-slate-500 bg-white p-2" value={modelId} onChange={(e) => setModelId(e.target.value)}>
            <option value="">Default (selected for this class)</option>
            {(models.data?.data.items ?? []).map((m) => (
              <option key={m.model_id} value={m.model_id}>
                {m.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="p-horizon" className="block font-semibold">
            Projection to year (2030 at most)
          </label>
          <select id="p-horizon" className="mt-1 w-full rounded border border-slate-500 bg-white p-2" value={horizon} onChange={(e) => setHorizon(Number(e.target.value))}>
            {HORIZONS.map((h) => (
              <option key={h} value={h}>
                {h}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="p-shift" className="block font-semibold">
            Scenario shift: {shift >= 0 ? "+" : ""}
            {shift.toFixed(2)} percentage points per year
          </label>
          <input
            id="p-shift"
            type="range"
            min={-1}
            max={1}
            step={0.05}
            value={shift}
            onChange={(e) => setShift(Number(e.target.value))}
            className="mt-2 w-full"
            aria-describedby="p-shift-help"
          />
          <p id="p-shift-help" className="text-sm text-slate-800">
            Moves this share from the class below each year, as an arithmetic assumption. Zero means no scenario.
          </p>
        </div>
        <div>
          <label htmlFor="p-from" className="block font-semibold">
            Shift taken from
          </label>
          <select id="p-from" className="mt-1 w-full rounded border border-slate-500 bg-white p-2" value={effectiveShiftFrom} onChange={(e) => setShiftFrom(e.target.value as (typeof SHIFT_FROM)[number])}>
            {shiftOptions.map((c) => (
              <option key={c} value={c}>
                {TARGET_LABELS[c]}
              </option>
            ))}
          </select>
        </div>
      </form>

      {run.isPending && !result ? <Loading label="Computing projection" /> : null}
      {run.error && !(run.error instanceof ApiError && run.error.body?.guardrail) ? <ErrorNote message={errorMessage(run.error)} /> : null}

      {banner ? <GuardrailBanner banner={banner} label="Projection notice (required)" /> : null}

      {result ? (
        <>
          <section aria-labelledby="chart-title" className="rounded border border-slate-300 bg-white p-4">
            <h2 id="chart-title" className="text-lg font-semibold">
              {TARGET_LABELS[target]}, {geoName}, to {horizon}
            </h2>
            <PlotlyFigure figure={result.data.figure} label={`Projection chart: ${TARGET_LABELS[target]} for ${geoName}`} height={380} />
            <Warnings warnings={result.guardrail.warnings} />
            <SourceFooter meta={result.meta} extra={`Model: ${modelName ?? "not reported"}.`} />
          </section>

          <section aria-labelledby="assump-title" className="rounded border border-slate-300 bg-white p-4">
            <h2 id="assump-title" className="text-lg font-semibold">
              Assumptions
            </h2>
            <ul className="mt-2 list-disc space-y-1 pl-6">
              {result.data.assumptions.map((a) => (
                <li key={a}>{a}</li>
              ))}
            </ul>
          </section>

          <section aria-labelledby="reliability-title" className="rounded border border-slate-300 bg-white p-4" data-testid="reliability-card">
            <h2 id="reliability-title" className="text-lg font-semibold">
              How reliable is this?
            </h2>
            <p className="text-sm text-slate-800">
              Checked on past years: the model was refitted on earlier data and compared with what was then observed.
            </p>
            <Reliability run={result.data} />
            <SourceFooter meta={result.meta} />
          </section>
        </>
      ) : null}
    </div>
  );
}

function Reliability({ run }: { run: RunResult }) {
  const b = run.backtest;
  const covered = (b.interval_coverage_80 * 100).toFixed(0);
  return (
    <>
    <dl className="mt-3 grid gap-3 sm:grid-cols-2">
      <div className="rounded border border-slate-300 p-3">
        <dt className="font-semibold">
          <DefinitionTooltip term="Typical error (MAE)" definition="Average size of the miss on past years, in share points of reporting area." />
        </dt>
        <dd>
          This model: {b.mae.toFixed(3)}. Simply carrying the last value forward (persistence baseline): {b.baseline_mae.toFixed(3)}.
          {b.mae < b.baseline_mae ? " This model did better than the baseline on past years." : " The baseline did at least as well as this model on past years."}
        </dd>
      </div>
      <div className="rounded border border-slate-300 p-3">
        <dt className="font-semibold">
          <DefinitionTooltip term="80% band coverage" definition="How often the actual past value fell inside the 80% band. Nominal is 80%." />
        </dt>
        <dd>About {covered}% of past values fell inside the 80% band (nominal 80%).</dd>
      </div>
      <div className="rounded border border-slate-300 p-3">
        <dt className="font-semibold">
          <DefinitionTooltip term="Quantity disagreement (QD)" definition="How much total area differs between the estimate and what was observed." />
        </dt>
        <dd>QD: how much total area differs. Value {b.quantity_disagreement.toFixed(3)}.</dd>
      </div>
      <div className="rounded border border-slate-300 p-3">
        <dt className="font-semibold">
          <DefinitionTooltip term="Allocation disagreement (AD)" definition="How much of the remaining difference lies in which classes or places the area falls into." />
        </dt>
        <dd>AD: how much of the remaining difference is in where and which classes the area is allocated. Value {b.allocation_disagreement.toFixed(3)}.</dd>
      </div>
    </dl>
    <p className="mt-3 text-sm text-slate-800">
      These measures describe agreement with past administrative data. They are not accuracy against field truth. Backtest test
      years: {b.test_years.join(", ")}; trained to {b.train_end}.
    </p>
    </>
  );
}
