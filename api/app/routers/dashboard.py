from fastapi import APIRouter
from ..envelope import envelope
from ..services.dashboard import build_panel
router=APIRouter()
@router.get('/panels/{panel_id}')
def panel(panel_id:str,geo_id:str|None=None):
    data,asof=build_panel(panel_id,geo_id)
    sources=[{'source_id':x['source_id'],'licence':'to-verify'} for x in data['indicators']]
    warnings=[]
    if any('retrieval date' in (x.get('caveat') or '') for x in data['indicators']): warnings.append('as_of is the retrieval date; MIS publication date not confirmed.')
    return envelope(data,as_of=asof,sources=sources,warnings=warnings)
