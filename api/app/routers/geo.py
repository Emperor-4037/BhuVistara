from fastapi import APIRouter
from ..envelope import envelope
from ..services.geo.boundaries import boundaries
from ..services.geo.choropleth import choropleth
from ..services.geo.layers import layers
from ..services.geo.lulc import zonal,agreement
router=APIRouter()
SRC=[{'source_id':'census_2011','licence':'to-verify'}]
@router.get('/boundaries')
def get_boundaries(level:str,parent_geo_id:str|None=None):
    return envelope(boundaries(level,parent_geo_id),as_of='2011-03-31',sources=SRC)
@router.get('/choropleth')
def get_choropleth(indicator_id:str,period:str,method:str='quantile'):
    d=choropleth(indicator_id,period,method)
    return envelope(d,as_of=d['indicator'].get('as_of') or '2021-06-30',sources=[{'source_id':d['indicator']['source_id'],'licence':'to-verify'}])
@router.get('/layers')
def get_layers():
    return envelope(layers(),as_of='2026-12-01',sources=[{'source_id':'bhuvan','licence':'nrsc-terms'}])
@router.get('/lulc/zonal')
def get_zonal(geo_id:str,product:str='esri_io_lulc_v02',year_from:int|None=None,year_to:int|None=None):
    return envelope(zonal(geo_id,product,year_from,year_to),as_of='2021-12-31',sources=[{'source_id':'esri_io','licence':'CC-BY-4.0'}])
@router.get('/lulc/agreement')
def get_agreement(geo_id:str,year:int=2021):
    d=agreement(geo_id,year)
    return envelope(d,as_of='2021-12-31',sources=[{'source_id':'esri_io','licence':'CC-BY-4.0'},{'source_id':'esa_worldcover','licence':'CC-BY-4.0'}],warnings=['Agreement between two satellite products, not accuracy against field data.'])
