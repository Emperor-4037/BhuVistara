CREATE TABLE IF NOT EXISTS bhu.geo_unit (
  geo_id text PRIMARY KEY,
  name text NOT NULL,
  level text NOT NULL CHECK (level IN ('state','district','mandal')),
  parent_geo_id text,
  vintage_epoch text NOT NULL,
  area_sqkm double precision,
  geometry geometry(MultiPolygon, 4326),
  web_geometry geometry(MultiPolygon, 4326)
);
CREATE TABLE IF NOT EXISTS bhu.geo_alias (
  alias text NOT NULL,
  canonical_name text,
  geo_id text,
  parent_geo_id text,
  vintage_epoch text,
  source_datasets text
);
CREATE TABLE IF NOT EXISTS bhu.lulc_class_crosswalk (
  product text NOT NULL,
  product_class text NOT NULL,
  product_class_label text,
  harmonised_class text,
  relation text NOT NULL CHECK (relation IN ('exact','partial','none')),
  notes text
);
CREATE TABLE IF NOT EXISTS bhu.wms_layer (
  layer_id text PRIMARY KEY,
  title text, wms_url text NOT NULL, wms_layer text NOT NULL,
  epoch text, kind text, bbox double precision[],
  attribution text NOT NULL, access_note text NOT NULL
);
CREATE TABLE IF NOT EXISTS bhu.lulc_zonal (
  geo_id text NOT NULL, product text NOT NULL, year integer NOT NULL,
  harmonised_class text NOT NULL, area_sqkm double precision, share double precision,
  effective_resolution_m double precision,
  PRIMARY KEY (geo_id, product, year, harmonised_class)
);
CREATE TABLE IF NOT EXISTS bhu.lulc_agreement (
  geo_id text NOT NULL, product_a text NOT NULL, product_b text NOT NULL,
  year integer NOT NULL, n_samples integer, sampling_design text,
  overall_agreement double precision, quantity_disagreement double precision,
  allocation_disagreement double precision, per_class jsonb,
  reference_is_ground_truth boolean NOT NULL DEFAULT false,
  PRIMARY KEY (geo_id, product_a, product_b, year)
);
