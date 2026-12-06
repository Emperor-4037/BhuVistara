import json,bisect
import numpy as np
from fastapi import HTTPException
from ...config import PROCESSED_ROOT
from ..indicators import get_indicator,get_values,public_indicator

def choropleth(indicator_id,period,method='quantile'):
    ind=get_indicator(indicator_id)
    if not ind.get('mappable'): raise HTTPException(422,'indicator is not mappable; table-only vintages are never choroplethed')
    rows=get_values(indicator_id,period_from=period,period_to=period)['values']
    rows=[x for x in rows if x['period_label']==str(period) and str(x['geo_id']).startswith('AP-D-')]
    vals=np.array([x['value'] for x in rows if x['value'] is not None],dtype=float)
    if len(rows)==0 or len(vals)==0: raise HTTPException(404,'no mappable values for period')
    if method=='equal_interval': breaks=list(np.linspace(vals.min(),vals.max(),6)[1:-1])
    elif method=='quantile': breaks=list(np.quantile(vals,[.2,.4,.6,.8]))
    else: raise HTTPException(422,'method must be quantile or equal_interval')
    bygeo={x['geo_id']:x['value'] for x in rows}
    fc=json.loads((PROCESSED_ROOT/'c4'/'geo_unit_web.geojson').read_text(encoding='utf-8'))
    for f in fc['features']:
        v=bygeo.get(f['properties']['geo_id'])
        f['properties']['value']=v
        f['properties']['class']=None if v is None else int(bisect.bisect_right(breaks,v))
    fc['legend']={'breaks':[float(x) for x in breaks],'method':method,'unit':ind['unit']}
    fc['indicator']=public_indicator(ind); fc['vintage_epoch']='2014-13dist'
    return fc
