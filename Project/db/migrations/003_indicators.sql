CREATE TABLE IF NOT EXISTS bhu.indicator (
  indicator_id text PRIMARY KEY,
  name text NOT NULL, definition text NOT NULL, unit text NOT NULL,
  numerator text, denominator text,
  category text NOT NULL CHECK (category IN ('official','audit','derived','context')),
  source_id text, dataset_id text, frequency text, caveat text,
  not_comparable_with jsonb, gap_ref jsonb, mappable boolean NOT NULL
);
CREATE TABLE IF NOT EXISTS bhu.indicator_value (
  indicator_id text NOT NULL REFERENCES bhu.indicator(indicator_id),
  geo_id text NOT NULL, period_label text NOT NULL,
  period_start date, period_end date, as_of_date date NOT NULL,
  as_of_basis text NOT NULL, value double precision,
  value_status text NOT NULL, note text, vintage_epoch text,
  PRIMARY KEY (indicator_id, geo_id, period_label)
);
CREATE TABLE IF NOT EXISTS bhu.dashboard_panel (
  panel_id text NOT NULL, geo_id text, title text NOT NULL,
  figure jsonb NOT NULL, indicators jsonb NOT NULL, gap_refs jsonb, notes jsonb
);
