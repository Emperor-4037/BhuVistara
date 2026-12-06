# Projection page brief

- Pickers: geography (state or one of the four focus districts), target class, model (only models listed by E19), horizon end.
- Horizon end never exceeds 2030; the control should clamp or disable later years.
- Scenario slider: `annual_shift_pp` from -1 to +1 percentage points per year, plus a `shift_from` class (`net_area_sown`, `fallow_total`, or `other`).
- Chart: observed series, estimate, 80% and 95% bands, and a vertical line at the last observed year. Land-cover satellite context, when available, is on a separate axis labelled "land cover (satellite)".
- The server-provided guardrail banner is non-dismissable and rendered above the chart on every projection view.
- Assumptions returned by E20 are shown verbatim beside the chart.
- Reliability card in plain language: show backtest MAE beside persistence baseline MAE, interval coverage, and quantity/allocation disagreement. Explain that QD is "how much total area differs" and AD is "how much of the remaining difference is in where/classes are allocated"; do not present either as accuracy against field truth.
