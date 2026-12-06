import json
import pandas as pd
from fastapi import HTTPException
from ...config import PROCESSED_ROOT
NOTE='Land cover classes; not comparable 1:1 with DES land-use categories.'
def zonal(geo_id,product='esri_io_lulc_v02',year_from=None,year_to=None):
    p=PROCESSED_ROOT/'lulc'/'lulc_zonal.parquet'
    rows=[]
    if p.exists():
        df=pd.read_parquet(p); df=df[(df.geo_id==geo_id)&(df['product']==product)]
        if year_from: df=df[df.year>=year_from]
        if year_to: df=df[df.year<=year_to]
        rows=df.to_dict('records')
        for x in rows:
            if x.get('harmonised_class')=='rangeland_other': x['harmonised_class']='rangeland'
    return {'rows':rows,'crosswalk_note':NOTE}
def agreement(geo_id,year=2021):
    p=PROCESSED_ROOT/'c4'/'lulc_agreement.json'
    if p.exists():
        for x in json.loads(p.read_text(encoding='utf-8')):
            if x['geo_id']==geo_id and int(x['year'])==int(year): return x
    raise HTTPException(404,'agreement not available for geo/year')
