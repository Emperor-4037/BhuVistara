import copy
import jsonschema
from fastapi.testclient import TestClient
from api.app.main import app
from test_contract_shapes import schema
from conftest import contract,openapi_nullable
from api.app.routers import repository as repository_router

client=TestClient(app)

def check_schema(obj,name):
 jsonschema.validate(obj,schema(name))

def check_response_schema(body,operation_id):
 c=contract()
 for ops in c['paths'].values():
  for op in ops.values():
   if op.get('operationId')==operation_id:
    rs=op['responses'].get('200') or op['responses'].get('201')
    sch=copy.deepcopy(rs['content']['application/json']['schema'])
    sch['components']=c['components']
    jsonschema.validate(body,openapi_nullable(sch))
    return
 raise KeyError(operation_id)

def test_every_contract_operation_has_example_request_coverage_and_schema(tmp_path,monkeypatch):
 ops=[]
 def add(operation_id,method,path,status=200,**kw): ops.append((operation_id,method,path,status,kw))
 add('getHealth','get','/api/v1/health')
 add('listDatasets','get','/api/v1/repository/datasets')
 add('getDataset','get','/api/v1/repository/datasets/ds_ap_nine_fold_lus_clean')
 add('listDocuments','get','/api/v1/repository/documents')
 add('getDocument','get','/api/v1/repository/documents/act_ap_land_ceiling_1973')
 add('getDocumentFile','get','/api/v1/repository/documents/act_ap_land_ceiling_1973/file')
 add('uploadFile','post','/api/v1/repository/uploads',status=201,files={'file':('contract_clean.csv',b'column\naggregate statistic\n','text/csv')},data={'title':'contract clean','source_url':'x','licence':'test'})
 add('ask','post','/api/v1/search/ask',json={'question':'What is a standard holding under the AP Land Ceiling Act?'})
 add('retrieve','post','/api/v1/search/retrieve',json={'query':'standard holding land ceiling','top_k':2})
 add('related','get','/api/v1/search/related?topic=land%20ceiling')
 add('listIndicators','get','/api/v1/indicators')
 add('getIndicatorValues','get','/api/v1/indicators/lus_non_agri_share/values?geo_id=AP-D-547&period_from=2021&period_to=2021')
 add('getPanel','get','/api/v1/dashboard/panels/ror_map_linkage')
 add('getBoundaries','get','/api/v1/geo/boundaries?level=district')
 add('getChoropleth','get','/api/v1/geo/choropleth?indicator_id=lus_non_agri_share&period=2021')
 add('listLayers','get','/api/v1/geo/layers')
 add('getLulcZonal','get','/api/v1/geo/lulc/zonal?geo_id=AP-D-547&year_from=2021&year_to=2021')
 add('getLulcAgreement','get','/api/v1/geo/lulc/agreement?geo_id=AP-D-547&year=2021',status=(200,404))
 add('listModels','get','/api/v1/projections/models')
 add('runProjection','post','/api/v1/projections/run',json={'geo_id':'AP-D-547','target_class':'non_agricultural_uses','horizon_end':2028})
 add('getBacktest','get','/api/v1/projections/backtest?geo_id=AP-D-547')
 assert len(ops)==21
 for operation_id,method,path,status,kw in ops:
  if operation_id=='uploadFile':
   monkeypatch.setattr(repository_router,"STORAGE_ROOT",tmp_path/"storage")
   monkeypatch.setattr(repository_router,"PROCESSED_ROOT",tmp_path/"processed")
  try:
   r=getattr(client,method)(path,**kw)
  finally:
   if operation_id=='uploadFile': monkeypatch.undo()
  wanted=status if isinstance(status,tuple) else (status,)
  assert r.status_code in wanted,(method,path,r.status_code,r.text[:300])
  if operation_id=='getDocumentFile':
   assert r.headers['content-type'].startswith('application/pdf') and r.content.startswith(b'%PDF')
   continue
  if operation_id=='getLulcAgreement' and r.status_code==404:
   assert {'error','detail'} <= set(r.json())
   continue
  body=r.json()
  check_response_schema(body,operation_id)
  if operation_id!='getHealth': assert {'data','meta','guardrail'} <= set(body)

def test_contract_schema_validation_for_representative_operation_payloads():
 rr=client.get('/api/v1/repository/datasets').json()['data']['items'][0]; check_schema(rr,'Dataset')
 rr=client.get('/api/v1/indicators').json()['data']['items'][0]; check_schema(rr,'Indicator')
 vals=client.get('/api/v1/indicators/lus_non_agri_share/values?geo_id=AP-D-547&period_from=2021&period_to=2021').json()['data']
 check_schema(vals['indicator'],'Indicator'); check_schema(vals['values'][0],'IndicatorValue')
 check_schema(client.get('/api/v1/dashboard/panels/ror_map_linkage').json()['data'],'Panel')
 check_schema(client.get('/api/v1/geo/boundaries?level=district').json()['data'],'FeatureCollection')
 check_schema(client.get('/api/v1/geo/layers').json()['data']['items'][0],'WmsLayer')
 rows=client.get('/api/v1/geo/lulc/zonal?geo_id=AP-D-547&year_from=2021&year_to=2021').json()['data']['rows']
 if rows: check_schema(rows[0],'ZonalRow')
 check_schema(client.get('/api/v1/projections/models').json()['data']['items'][0],'ProjectionModel')
 check_schema(client.get('/api/v1/projections/backtest?geo_id=AP-D-547').json()['data']['items'][0],'Backtest')
