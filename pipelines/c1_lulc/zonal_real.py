import json, math, time
import numpy as np
import pandas as pd
from pathlib import Path
from pystac_client import Client
import planetary_computer
import rasterio
from rasterio.windows import from_bounds
from rasterio.warp import transform_geom
from rasterio.features import geometry_mask
from shapely.geometry import shape, box, mapping
from api.app.config import PROCESSED_ROOT, FOCUS_DISTRICTS

STAC='https://planetarycomputer.microsoft.com/api/stac/v1'
ESRI={1:'water',2:'trees',4:'rangeland_other',5:'crops',7:'built',8:'bare',9:'bare',11:'rangeland_other'}
ESA={10:'trees',20:'rangeland_other',30:'rangeland_other',40:'crops',50:'built',60:'bare',70:'bare',80:'water',90:'rangeland_other',95:'trees',100:'rangeland_other'}
TARGET=100.0

def stac_items(collection,bbox,year):
    cat=Client.open(STAC)
    items=list(cat.search(collections=[collection],bbox=bbox,datetime=f'{year}-06-01/{year}-06-02',max_items=20).items())
    if not items: raise RuntimeError(f'no STAC item {collection} {year} bbox={bbox}')
    return [planetary_computer.sign(x).assets['data'].href for x in items]

def geom_features():
    fc=json.loads((PROCESSED_ROOT/'c4'/'geo_unit.geojson').read_text())
    return {f['properties']['geo_id']:f for f in fc['features'] if f['properties']['geo_id'] in FOCUS_DISTRICTS}

def zonal_one(urls,feat,factor=10):
    from rasterio.merge import merge
    geom=shape(feat['geometry'])
    counts={}; resvals=[]; polyareas=[]
    for url in urls:
        srcs=[rasterio.open(url)]
        try:
            crs=srcs[0].crs
            tg=transform_geom('EPSG:4326',crs,mapping(geom))
            target=TARGET*factor/10
            arr,tr=merge(srcs,bounds=shape(tg).bounds,res=(target,target),resampling=rasterio.enums.Resampling.nearest,nodata=0)
            mask=geometry_mask([tg],out_shape=arr[0].shape,transform=tr,invert=True,all_touched=True)
            vals=arr[0][mask&(arr[0]!=0)]
            pixarea=abs(tr.a*tr.e)/1e6
            for c in vals:
                # Esri class 10 (clouds) is excluded by the approved crosswalk.
                h=ESRI.get(int(c))
                if h is not None: counts.setdefault(h,[0,pixarea]); counts[h][0]+=1
            resvals.append(float((abs(tr.a)+abs(tr.e))/2)); polyareas.append(float(shape(tg).area/1e6))
        except rasterio.errors.RasterioError:
            raise
        finally:
            for x in srcs: x.close()
    rows=[]
    # Tiles do not overlap materially; pixel size is the same 10 m product grid in each UTM zone.
    total=sum(v[0] for v in counts.values()); area_total=sum(n*pa for n,pa in counts.values())
    for h,(n,pa) in sorted(counts.items()): rows.append({'geo_id':feat['properties']['geo_id'],'product':'esri_io_lulc_v02','harmonised_class':h,'area_sqkm':float(n*pa),'share':float(n/total) if total else 0,'pixel_count':int(n)})
    poly_area=max(polyareas) if polyareas else 0
    return rows,{'area_total':float(area_total),'polygon_area':float(poly_area),'ratio':float(area_total/poly_area) if poly_area else None,'effective_resolution_m':sum(resvals)/len(resvals) if resvals else 0}
def run(max_years=None):
    feats=geom_features(); years=list(range(2017,2024))
    if max_years: years=years[:max_years]
    allrows=[]; checks=[]; errors=[]
    cache={}
    for gid,feat in feats.items():
        bbox=list(shape(feat['geometry']).bounds)
        for year in years:
            try:
                key=(gid,year)
                if key not in cache: cache[key]=stac_items('io-lulc-annual-v02',bbox,year)
                rows,chk=zonal_one(cache[key],feat)
                for r in rows: r['year']=year; r['effective_resolution_m']=chk['effective_resolution_m']
                chk.update({'geo_id':gid,'year':year}); allrows.extend(rows); checks.append(chk); print('zonal',gid,year,chk)
            except Exception as e:
                errors.append({'geo_id':gid,'year':year,'error':repr(e)}); print('ERROR',gid,year,repr(e))
    out=PROCESSED_ROOT/'lulc'; out.mkdir(parents=True,exist_ok=True)
    if allrows:
        df=pd.DataFrame(allrows)[['geo_id','product','year','harmonised_class','area_sqkm','share','effective_resolution_m']]
        df.to_parquet(out/'lulc_zonal.parquet',index=False)
    pd.DataFrame(checks).to_csv(out/'zonal_area_checks.csv',index=False)
    (out/'lulc_errors.json').write_text(json.dumps(errors,indent=2))
    print({'rows':len(allrows),'checks':len(checks),'errors':len(errors)})
if __name__=='__main__': run()
