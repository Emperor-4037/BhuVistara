import json
from fastapi import HTTPException
from ...config import PROCESSED_ROOT

def boundaries(level,parent_geo_id=None):
    if level=='district': path=PROCESSED_ROOT/'c4'/'geo_unit_web.geojson'
    elif level=='mandal': path=PROCESSED_ROOT/'c4'/'mandals_web.geojson'
    else: raise HTTPException(422,'level must be district or mandal')
    fc=json.loads(path.read_text(encoding='utf-8'))
    if parent_geo_id: fc['features']=[f for f in fc['features'] if f['properties'].get('parent_geo_id')==parent_geo_id]
    return fc
