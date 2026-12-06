"use client";

import createPlotlyComponent from "react-plotly.js/factory";
import Plotly from "plotly.js-dist-min";

const Plot = createPlotlyComponent(Plotly);

export default function PlotInner({
  data,
  layout,
  height,
}: {
  data: unknown[];
  layout: Record<string, unknown>;
  height: number;
}) {
  return (
    <Plot
      data={data as never[]}
      layout={{ autosize: true, margin: { l: 56, r: 16, t: 48, b: 48 }, ...layout, height }}
      config={{ displaylogo: false, responsive: true, modeBarButtonsToRemove: ["lasso2d", "select2d"] }}
      useResizeHandler
      style={{ width: "100%", height }}
    />
  );
}
