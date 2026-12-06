CREATE SCHEMA IF NOT EXISTS bhu;
CREATE TYPE bhu.pii_status AS ENUM ('none','aggregate_only','blocked');
CREATE TYPE bhu.doc_type AS ENUM ('act','rules','amendment','guideline','sop','manual','metadata','research','review');
CREATE TYPE bhu.jurisdiction AS ENUM ('AP','Central','Other-State');
CREATE TYPE bhu.legal_status AS ENUM ('in_force','amended','repealed','non_statutory','unknown');
CREATE TYPE bhu.corpus_tier AS ENUM ('must','should');
CREATE TABLE bhu.source (
  source_id text PRIMARY KEY, name text NOT NULL, publisher text, homepage_url text,
  licence text NOT NULL, access_conditions text, notes text
);
CREATE TABLE bhu.dataset (
  dataset_id text PRIMARY KEY, title text NOT NULL, source_id text REFERENCES bhu.source,
  file_path text NOT NULL, sha256 text NOT NULL, format text, row_count integer,
  spatial_coverage text, temporal_coverage text, as_of_date date NOT NULL,
  as_of_basis text NOT NULL CHECK (as_of_basis IN ('published','reference_period','retrieved')),
  retrieved_at date NOT NULL, licence text NOT NULL, pii_status bhu.pii_status NOT NULL,
  quality_flags jsonb, cleaning_log text, version text, component_tags text[]
);
CREATE TABLE bhu.document (
  doc_id text PRIMARY KEY, title text NOT NULL, short_title text, doc_type bhu.doc_type NOT NULL,
  jurisdiction bhu.jurisdiction NOT NULL, issuing_body text, year integer,
  effective_from date, legal_status bhu.legal_status NOT NULL, status_checked_on date,
  source_id text REFERENCES bhu.source, source_url text, licence text NOT NULL,
  sha256 text NOT NULL, pages integer, ocr_pages integer[], language text,
  file_path text NOT NULL, corpus_tier bhu.corpus_tier NOT NULL
);
CREATE TABLE bhu.chunk (
  chunk_id text PRIMARY KEY, doc_id text REFERENCES bhu.document NOT NULL,
  ordinal integer NOT NULL, section_path text, page_start integer, page_end integer,
  text text NOT NULL, n_chars integer NOT NULL, is_ocr boolean NOT NULL DEFAULT false
);
CREATE TABLE bhu.upload_scan (
  upload_id text PRIMARY KEY, filename text, sha256 text, pii_hits jsonb,
  decision text NOT NULL CHECK (decision IN ('accepted','rejected')), ts timestamptz NOT NULL DEFAULT now()
);
