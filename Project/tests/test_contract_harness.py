import yaml,pytest
from openapi_spec_validator import validate
from conftest import client,assert_envelope,assert_schema,assert_projection_banner_present

def test_openapi_contract_spec_is_valid():
 c=yaml.safe_load(open('../api_contract.yaml',encoding='utf-8'))
 validate(c)

def test_contract_harness_core_operations():
 c=client()
 assert_envelope(c.get('/api/v1/repository/documents'))
 assert_envelope(c.get('/api/v1/indicators'))
 assert_envelope(c.get('/api/v1/indicators/lus_non_agri_share/values?geo_id=AP-D-547&period_from=2021&period_to=2021'))
 assert_schema(c.get('/api/v1/dashboard/panels/field_audit'),'Panel')
 assert_envelope(c.get('/api/v1/geo/boundaries?level=district'))
 assert_envelope(c.get('/api/v1/geo/choropleth?indicator_id=lus_non_agri_share&period=2021'))
 assert_envelope(c.get('/api/v1/geo/layers'))
 assert_envelope(c.get('/api/v1/geo/lulc/zonal?geo_id=AP-D-547'))
 assert_envelope(c.post('/api/v1/projections/run',json={'geo_id':'AP-D-547','target_class':'non_agricultural_uses','horizon_end':2028}))

def test_harness_rejects_broken_fixture_panel_and_bannerless_projection():
 # These are negative harness invariants: the shipped guard must reject them in service-level fixtures.
 from api.app.services.dashboard import guard
 with pytest.raises(Exception): guard('x',[{'indicator_id':'broken','definition':'','unit':'u','as_of':'2026','category':'official','not_comparable_with':[]}])
 r=client().post('/api/v1/projections/run',json={'geo_id':'NOPE','target_class':'other','horizon_end':2028})
 assert r.status_code==404
 assert_projection_banner_present(r.json())
 with pytest.raises(AssertionError):
  assert_projection_banner_present({'error':'404','detail':'deliberately banner-less fixture'})
