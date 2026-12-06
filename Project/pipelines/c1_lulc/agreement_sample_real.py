import json, os, time
import numpy as np
import pandas as pd
import rasterio
from rasterio.enums import Resampling
from rasterio.features import geometry_mask
from rasterio.merge import merge
from rasterio.transform import rowcol
from rasterio.warp import transform_geom, transform
from rasterio.windows import Window
from shapely.geometry import shape, mapping
from pystac_client import Client
import planetary_computer
from api.app.config import PROCESSED_ROOT
from .zonal_real import geom_features, stac_items, ESRI, ESA, STAC

PER_CLASS = 200
BLOCK = 512
OUT = PROCESSED_ROOT / "lulc"
PARTS = OUT / "agreement_parts"
GDAL_ENV = dict(GDAL_HTTP_TIMEOUT=60, GDAL_HTTP_MAX_RETRY=5, GDAL_HTTP_RETRY_DELAY=3, GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR")

def retry(fn, tries=4):
    for i in range(tries):
        try:
            return fn()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))

def candidates(urls, feat, rng):
    geom = shape(feat["geometry"]); pools = {}
    for url in urls:
        def draw():
            with rasterio.open(url) as ds:
                tg = transform_geom("EPSG:4326", ds.crs, mapping(geom))
                arr, tr = merge([ds], bounds=shape(tg).bounds, res=(100, 100), resampling=Resampling.nearest, nodata=0)
                return arr[0], tr, ds.crs, geometry_mask([tg], out_shape=arr[0].shape, transform=tr, invert=True, all_touched=True)
        vals, tr, crs, mask = retry(draw)
        rows, cols = np.nonzero(mask & np.isin(vals, list(ESRI)))
        if len(rows) == 0:
            continue
        cls = vals[rows, cols]
        for c in np.unique(cls):
            ix = np.flatnonzero(cls == c)
            sel = rng.choice(ix, min(PER_CLASS, len(ix)), replace=False)
            x = tr.c + (cols[sel] + 0.5) * tr.a + rng.uniform(-50, 50, len(sel))
            y = tr.f + (rows[sel] + 0.5) * tr.e + rng.uniform(-50, 50, len(sel))
            lon, lat = transform(crs, "EPSG:4326", x, y)
            pools.setdefault(ESRI[int(c)], []).extend(zip(np.asarray(lon).tolist(), np.asarray(lat).tolist()))
    chosen = {}
    for h, pts in pools.items():
        ix = rng.choice(len(pts), min(PER_CLASS, len(pts)), replace=False)
        chosen[h] = [pts[int(i)] for i in ix]
    return chosen

def sample_tile(url, lon, lat):
    def read_all():
        out = np.zeros(len(lon), dtype=np.uint8)
        with rasterio.open(url) as ds:
            xs, ys = transform("EPSG:4326", ds.crs, lon, lat)
            rows, cols = rowcol(ds.transform, xs, ys)
            rows, cols = np.asarray(rows), np.asarray(cols)
            ok = (rows >= 0) & (rows < ds.height) & (cols >= 0) & (cols < ds.width)
            keys = np.stack([rows // BLOCK, cols // BLOCK], axis=1)
            for br, bc in np.unique(keys[ok], axis=0):
                idx = np.flatnonzero(ok & (keys[:, 0] == br) & (keys[:, 1] == bc))
                r0, c0 = int(br) * BLOCK, int(bc) * BLOCK
                win = Window(c0, r0, min(BLOCK, ds.width - c0), min(BLOCK, ds.height - r0))
                blk = ds.read(1, window=win)
                out[idx] = blk[rows[idx] - r0, cols[idx] - c0]
        return out
    return retry(read_all)

def native_values(urls, lon, lat):
    result = np.zeros(len(lon), dtype=np.uint8)
    for url in urls:
        todo = np.flatnonzero(result == 0)
        if len(todo) == 0:
            break
        vals = sample_tile(url, np.asarray(lon)[todo], np.asarray(lat)[todo])
        result[todo] = vals
    return result

def run_district(gid, feat, areas):
    t0 = time.time()
    bbox = list(shape(feat["geometry"]).bounds)
    esri_urls = stac_items("io-lulc-annual-v02", bbox, 2021)
    cat = Client.open(STAC)
    esa_items = retry(lambda: list(cat.search(collections=["esa-worldcover"], bbox=bbox, datetime="2021-06-01/2021-06-02", max_items=20).items()))
    esa_urls = [planetary_computer.sign(x).assets["map"].href for x in esa_items]
    rng = np.random.default_rng(42)
    chosen = candidates(esri_urls, feat, rng)
    lon, lat, label = [], [], []
    for h, pts in chosen.items():
        for x, y in pts:
            lon.append(x); lat.append(y); label.append(h)
    print(f"{gid}: candidates {len(lon)} in {time.time()-t0:.0f}s", flush=True)
    lon = np.asarray(lon); lat = np.asarray(lat)
    a_val = native_values(esri_urls, lon, lat)
    print(f"{gid}: esri read done {time.time()-t0:.0f}s", flush=True)
    b_val = native_values(esa_urls, lon, lat)
    print(f"{gid}: esa read done {time.time()-t0:.0f}s", flush=True)
    keep = [i for i in range(len(lon)) if a_val[i] and b_val[i] and int(a_val[i]) in ESRI and int(b_val[i]) in ESA]
    df = pd.DataFrame({
        "geo_id": gid, "lon": lon[keep], "lat": lat[keep],
        "a": [ESRI[int(a_val[i])] for i in keep], "b": [ESA[int(b_val[i])] for i in keep],
        "esri_class": [int(a_val[i]) for i in keep], "esa_class": [int(b_val[i]) for i in keep],
        "stratum_area_sqkm": [float(areas.get(label[i], 0.0)) for i in keep], "year": 2021,
    })
    PARTS.mkdir(parents=True, exist_ok=True)
    df.to_parquet(PARTS / f"{gid}.parquet", index=False)
    print(f"{gid}: wrote {len(df)} rows in {time.time()-t0:.0f}s; per class {df.a.value_counts().to_dict()}", flush=True)
    return len(df)

def run(districts=None):
    z = pd.read_parquet(OUT / "lulc_zonal.parquet"); z = z[z.year.eq(2021)]
    feats = geom_features()
    errors = []
    order = districts or ["AP-D-547", "AP-D-544", "AP-D-553", "AP-D-545"]
    with rasterio.Env(**GDAL_ENV):
        for gid in order:
            areas = z[z.geo_id.eq(gid)].set_index("harmonised_class").area_sqkm.to_dict()
            try:
                run_district(gid, feats[gid], areas)
            except Exception as e:
                errors.append({"geo_id": gid, "error": repr(e)}); print("ERROR", gid, repr(e), flush=True)
    parts = sorted(PARTS.glob("*.parquet"))
    df = pd.concat([pd.read_parquet(p) for p in parts], ignore_index=True) if parts else pd.DataFrame()
    df.to_parquet(OUT / "agreement_samples.parquet", index=False)
    (OUT / "agreement_sample_errors.json").write_text(json.dumps(errors, indent=2), encoding="utf-8")
    print({"rows": len(df), "districts_done": sorted(df.geo_id.unique().tolist()) if len(df) else [], "errors": len(errors)}, flush=True)

if __name__ == "__main__":
    import sys
    run(sys.argv[1:] or None)
