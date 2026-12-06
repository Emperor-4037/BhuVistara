# C4 land-cover extraction methods

## Zonal extraction

Product: Esri / Impact Observatory `io-lulc-annual-v02`, years 2017–2023, accessed through Microsoft Planetary Computer STAC. Districts are the four focus 2011 parent districts. Each district/year mosaic is read at 100 m × 100 m effective pixels using nearest-neighbour decimation and clipped to the district polygon. Areas use the UTM pixel size at that effective resolution (0.01 sq km per pixel). The effective resolution is recorded in `lulc_zonal.parquet`.

Attribution: Esri / Impact Observatory, ESA WorldCover, CC BY 4.0.

The 100 m clip is an approximation: whole effective pixels are counted with `all_touched=True`, so coastal/boundary pixels can over-cover the polygon slightly. Current area totals are within about 0.32–0.64% of polygon area for all focus-district/year rows, well within the 2% quality threshold.

## Agreement sample

Design (reduced after one failed attempt, documented here): stratified sample by Esri class, 200 points per Esri class stratum per district, drawn from a 100 m decimated Esri 2021 map inside the district polygon, with a uniform random offset of up to 50 m inside each drawn pixel. Each point is read at native resolution from Esri io-lulc 2021 and ESA WorldCover 2021 v200. Reads are grouped per 512 x 512 COG block and read as windows (not per point), with GDAL HTTP timeouts and up to four retries per read. Districts are processed one at a time and each is persisted before the next starts (`data/processed/lulc/agreement_parts/`).

Outcome of the bounded retry (wall time about 9 minutes, zero errors): all four focus districts completed, 1,200 candidate points each (1,157 for Anantapur), 4,757 valid pairs in total. Points are dropped only when either product is unmapped or nodata (for example Esri class 10 clouds), so per-class counts below 200 are expected.

Agreement is inter-product only: `reference_is_ground_truth=false`. Quantity and allocation disagreement use the stratum-area-weighted confusion matrix (`pipelines/c4_geo/agreement.py`), with Q + A = 1 - OA exactly.

| District | n (valid pairs) | Overall agreement | Quantity disagreement | Allocation disagreement |
|---|---:|---:|---:|---:|
| Krishna (AP-D-547) | 1200 | 0.621 | 0.252 | 0.127 |
| Visakhapatnam (AP-D-544) | 1200 | 0.628 | 0.208 | 0.165 |
| Anantapur (AP-D-553) | 1157 | 0.554 | 0.208 | 0.238 |
| East Godavari (AP-D-545) | 1200 | 0.601 | 0.242 | 0.157 |

These are agreement numbers between two satellite products, not accuracy against field data.

## LU/LC guard

DES nine-fold statistics are land use (legal/administrative). Esri, ESA and Bhuvan raster themes are land cover. All DES crosswalk rows are `partial`; no choropleth or dashboard panel equates them one-to-one.

## K2 before/after panel decision

K2 is intentionally skipped in this backend phase. The workspace corpus documents many statutes and programme milestones, but I could not identify a dated policy event within the usable 2014–2021 LUS panel that is both clearly sourceable in the workspace and plausibly linked to a specific nine-fold indicator without relying on external interpretation. Manufacturing such a panel would violate the guardrail; the confounder notebook remains descriptive only.
