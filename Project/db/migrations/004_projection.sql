CREATE TABLE bhu.projection_model (
  model_id text PRIMARY KEY, name text NOT NULL, version text, target text,
  features jsonb, train_start integer, train_end integer,
  selection_metric text, model_card_path text
);
CREATE TABLE bhu.backtest_metric (
  model_id text REFERENCES bhu.projection_model, geo_id text NOT NULL,
  target_class text NOT NULL, train_end integer NOT NULL, test_years integer[],
  mae double precision, rmse double precision, interval_coverage_80 double precision,
  quantity_disagreement double precision, allocation_disagreement double precision,
  PRIMARY KEY (model_id, geo_id, target_class, train_end)
);
CREATE TABLE bhu.projection_run (
  run_id text PRIMARY KEY, model_id text REFERENCES bhu.projection_model,
  scenario jsonb, horizon_end integer NOT NULL CHECK (horizon_end <= 2030), created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE bhu.projection_value (
  run_id text REFERENCES bhu.projection_run, geo_id text NOT NULL, year integer NOT NULL,
  target_class text NOT NULL, estimate double precision, lo80 double precision,
  hi80 double precision, lo95 double precision, hi95 double precision,
  PRIMARY KEY (run_id, geo_id, year, target_class)
);
CREATE TABLE bhu.rag_log (
  query_id bigserial PRIMARY KEY, ts timestamptz NOT NULL DEFAULT now(), question_text text,
  abstained boolean, abstain_reason text, n_citations integer,
  retrieval_top_score double precision, latency_ms integer
);
