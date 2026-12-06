from fastapi import APIRouter,HTTPException
from ..envelope import envelope
from ..services.indicators import list_indicators,get_values
router=APIRouter()
@router.get('')
def indicators(category:str|None=None,mappable:bool|None=None):
    items=list_indicators(category,mappable)
    asof=max([x.get('as_of') or '' for x in items],default='2026-12-01')
    return envelope({'items':items},as_of=asof,sources=[{'source_id':'des_ndap','licence':'to-verify'}])
@router.get('/{indicator_id}/values')
def values(indicator_id:str,geo_id:str|None=None,level:str|None=None,period_from:str|None=None,period_to:str|None=None):
    try: data=get_values(indicator_id,geo_id,level,period_from,period_to)
    except KeyError: raise HTTPException(404,'unknown indicator_id')
    return envelope(data,as_of=data['indicator'].get('as_of') or '2026-12-01',sources=[{'source_id':data['indicator']['source_id'],'licence':'to-verify'}])
