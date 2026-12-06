export type Meta = {
  as_of: string;
  sources: { source_id: string; licence?: string }[];
  generated_at: string;
};

export type Guardrail = {
  banner: string | null;
  warnings: string[];
  abstained: boolean;
  abstain_reason?: "low_retrieval_score" | "insufficient_support" | "out_of_scope_legal_advice" | "llm_unavailable";
};

export type Envelope<T> = { data: T; meta: Meta; guardrail: Guardrail };

export type ApiErrorBody = { error: string; detail?: string; guardrail?: Partial<Guardrail> };

export type Indicator = {
  indicator_id: string;
  name: string;
  definition: string;
  unit: string;
  numerator?: string;
  denominator?: string;
  category: "official" | "audit" | "derived" | "context";
  source_id: string;
  dataset_id?: string;
  frequency?: string;
  caveat?: string;
  not_comparable_with?: string[];
  gap_ref?: string[];
  as_of?: string;
  as_of_basis?: string;
};

export type IndicatorValue = {
  geo_id: string;
  period_label: string;
  period_start?: string;
  period_end?: string;
  as_of_date: string;
  as_of_basis: "published" | "reference_period" | "retrieved";
  value: number | null;
  value_status: "reported" | "derived" | "rolled_up";
  note?: string;
  vintage_epoch?: string;
};

export type Panel = {
  panel_id: string;
  title: string;
  figure: { data: unknown[]; layout: Record<string, unknown> };
  indicators: Indicator[];
  gap_refs?: string[];
  notes?: string[];
};

export type Passage = {
  chunk_id: string;
  doc_id: string;
  title: string;
  section_path: string;
  page_start: number;
  page_end: number;
  score: number;
  text: string;
  is_ocr: boolean;
  legal_status: string;
};

export type Citation = {
  ref: number;
  chunk_id: string;
  doc_id: string;
  title: string;
  section_path?: string;
  page_start: number;
  page_end?: number;
  legal_status: string;
  status_checked_on: string | null;
  is_ocr?: boolean;
  quote: string;
  source_url?: string;
};

export type AnswerSentence = { text: string; citations: string[]; support_score: number };

export type AskResult = {
  answer: AnswerSentence[];
  citations: Citation[];
  dropped_sentences: number;
  retrieval_top_score?: number;
  closest_passages?: Passage[];
};

export type Document = {
  doc_id: string;
  title: string;
  doc_type: string;
  jurisdiction: string;
  issuing_body?: string;
  year?: number;
  effective_from?: string | null;
  legal_status: string;
  status_checked_on: string | null;
  licence: string;
  pages?: number;
  ocr_pages?: number[];
  sha256?: string;
  file_path?: string;
  retrieved_at?: string;
  as_of_date?: string;
  as_of_basis?: string;
  pii_status?: string;
  quality_flags?: Record<string, unknown>;
  source_url?: string;
};

export type Dataset = {
  dataset_id: string;
  title: string;
  source_id: string;
  format?: string;
  row_count?: number | null;
  spatial_coverage?: string;
  temporal_coverage?: string;
  as_of_date: string;
  as_of_basis: "published" | "reference_period" | "retrieved";
  retrieved_at: string;
  licence: string;
  pii_status: "none" | "aggregate_only" | "blocked";
  sha256: string;
  quality_flags?: Record<string, unknown>;
  component_tags?: string[];
  cleaning_log?: string;
};

export type UploadResult = {
  upload_id: string;
  decision: "accepted" | "rejected";
  dataset_id: string | null;
  pii_hits: { type: string; count: number; pages?: number[] }[];
};

export type FeatureCollection = {
  type: "FeatureCollection";
  features: {
    type: "Feature";
    geometry: unknown;
    properties: { geo_id: string; name: string; value?: number | null; class?: number | null; [k: string]: unknown };
  }[];
  legend?: { breaks: number[]; method: string; unit: string };
  indicator?: Indicator;
  vintage_epoch?: string;
};

export type WmsLayer = {
  layer_id: string;
  title?: string;
  wms_url: string;
  wms_layer: string;
  epoch?: string;
  kind?: "land_cover" | "wasteland" | "boundary";
  bbox?: number[];
  attribution: string;
  access_note: string;
};

export type ZonalRow = {
  geo_id: string;
  product: string;
  year: number;
  harmonised_class: string;
  area_sqkm: number;
  share: number;
};

export type Agreement = {
  geo_id: string;
  product_a: string;
  product_b: string;
  year: number;
  n_samples: number;
  sampling_design?: string;
  overall_agreement: number;
  quantity_disagreement: number;
  allocation_disagreement: number;
  per_class?: Record<string, { user_agreement: number | null; producer_agreement: number | null }>;
  reference_is_ground_truth: boolean;
};

export type ProjectionModel = {
  model_id: string;
  name: string;
  target_classes: string[];
  train_start: number;
  train_end: number;
  max_horizon: number;
  beats_baseline: boolean;
  model_card_url: string;
};

export type Backtest = {
  model_id: string;
  geo_id: string;
  target_class: string;
  train_end: number;
  test_years: number[];
  mae: number;
  rmse: number;
  interval_coverage_80: number;
  quantity_disagreement: number;
  allocation_disagreement: number;
  baseline_mae: number;
};

export type RunResult = {
  run_id: string;
  model_id: string;
  series: {
    year: number;
    observed: number | null;
    estimate: number | null;
    lo80: number | null;
    hi80: number | null;
    lo95: number | null;
    hi95: number | null;
  }[];
  figure: { data: unknown[]; layout: Record<string, unknown> };
  backtest: Backtest;
  assumptions: string[];
};

export type RelatedItem = { doc_id: string; title: string; doc_type: string; score: number; reason: string };

export type Health = { status: string; db: string; qdrant: string; llm: string; data_version: string };
