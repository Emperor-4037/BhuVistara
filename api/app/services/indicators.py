import ast,json
import pandas as pd
from functools import lru_cache
from ..config import PROCESSED_ROOT, STATE_GEO_ID

def _list(x):
    if isinstance(x,list): return x
    if pd.isna(x) or x=='': return []
    try: return ast.literal_eval(str(x))
    except Exception: return [str(x)]

@lru_cache(maxsize=1)
def registry():
    df=pd.read_csv(PROCESSED_ROOT/'c3'/'indicator.csv')
    rows=[]
    for r in df.to_dict('records'):
        for k in ['numerator','denominator','dataset_id','frequency','caveat','as_of','as_of_basis']:
            if pd.isna(r.get(k)): r[k]=None
        r['not_comparable_with']=_list(r.get('not_comparable_with'))
        r['gap_ref']=_list(r.get('gap_ref'))
        r['mappable']=bool(r.get('mappable'))
        rows.append(r)
    return rows

@lru_cache(maxsize=1)
def values_df():
    return pd.read_parquet(PROCESSED_ROOT/'c3'/'indicator_value.parquet')

def public_indicator(r):
    keys=['indicator_id','name','definition','unit','numerator','denominator','category','source_id','dataset_id','frequency','caveat','not_comparable_with','gap_ref','as_of','as_of_basis']
    return {k:r.get(k) for k in keys if r.get(k) is not None or k in ['indicator_id','name','definition','unit','category','source_id']}

def list_indicators(category=None,mappable=None):
    rows=registry()
    if category: rows=[r for r in rows if r['category']==category]
    if mappable is not None: rows=[r for r in rows if bool(r['mappable'])==bool(mappable)]
    return [public_indicator(r) for r in rows]

def get_indicator(indicator_id):
    for r in registry():
        if r['indicator_id']==indicator_id: return r
    raise KeyError(indicator_id)

def get_values(indicator_id,geo_id=None,level=None,period_from=None,period_to=None):
    r=get_indicator(indicator_id); df=values_df(); df=df[df.indicator_id==indicator_id].copy()
    if geo_id:
        wanted=str(geo_id).split(','); df=df[df.geo_id.isin(wanted)]
    if level=='state': df=df[df.geo_id.eq(STATE_GEO_ID)]
    if level=='district': df=df[df.geo_id.str.startswith(('AP-D','AP-T'))]
    if period_from: df=df[df.period_label.astype(str)>=str(period_from)]
    if period_to: df=df[df.period_label.astype(str)<=str(period_to)]
    vals=[]
    for x in df.sort_values(['period_label','geo_id']).to_dict('records'):
        vals.append({k:x.get(k) for k in ['geo_id','period_label','as_of_date','as_of_basis','value','value_status','note']})
    return {'indicator':public_indicator(r),'values':vals}
