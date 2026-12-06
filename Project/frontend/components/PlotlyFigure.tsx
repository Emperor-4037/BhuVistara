"use client";

import dynamic from "next/dynamic";

const PlotInner = dynamic(() => import("./PlotInner"), {
  ssr: false,
  loading: () => <p role="status" className="py-8 text-slate-800">Loading chart…</p>,
});

export function PlotlyFigure({
  figure,
  label,
  height = 360,
}: {
  figure: { data: unknown[]; layout: Record<string, unknown> };
  label: string;
  height?: number;
}) {
  return (
    <div role="img" aria-label={label} className="w-full">
      <PlotInner data={figure.data} layout={figure.layout} height={height} />
    </div>
  );
}
