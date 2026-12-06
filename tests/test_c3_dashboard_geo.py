import pandas as pd, pytest
from fastapi import HTTPException
from api.app.services.dashboard import guard,build_panel
from api.app.services.geo.choropleth import choropleth
from conftest import client,assert_envelope,assert_schema

def base(iid='x',category='official'):
 return {'indicator_id':iid,'definition':'d','unit':'u','as_of':'2026-12-01','category':category,'not_comparable_with':[]}

def test_definition_guard_missing_definition():
 x=base(); x['definition']=''
 with pytest.raises(HTTPException): guard('lus_trend',[x])

def test_definition_guard_not_comparable_pair():
 a=base('a'); b=base('b'); a['not_comparable_with']=['b']
 with pytest.raises(HTTPException): guard('state_comparison',[a,b])

def test_definition_guard_audit_outside_field_audit():
 with pytest.raises(HTTPException): guard('lus_trend',[base('audit','audit')])

def test_etl_quality_state_reporting_area_and_join():
 iv=pd.read_parquet('data/processed/c3/indicator_value.parquet')
 x=iv[(iv.indicator_id=='lus_reporting_area_ha')&(iv.geo_id=='AP-S-28')&(iv.period_label.isin(['2021','2022','2023']))]
 assert sorted(x.value.round(0).astype(int).tolist())==[16296690]*3
 y=iv[(iv.indicator_id=='lus_non_agri_share')&(iv.period_label=='2021')&iv.geo_id.str.startswith('AP-D-')]
 assert y.geo_id.nunique()==13

def test_e11_e12_e13_contract_shapes():
 c=client(); assert_envelope(c.get('/api/v1/indicators'))
 r=c.get('/api/v1/indicators/lus_non_agri_share/values?geo_id=AP-D-547&period_from=2021&period_to=2021'); assert_envelope(r)
 for p in ['lus_trend','ror_map_linkage','svamitva_stages','field_audit']:
  rr=c.get('/api/v1/dashboard/panels/'+p); assert_schema(rr,'Panel')

def test_ninefold_components_sum_reporting_area_within_5ha():
 df=pd.read_parquet('data/processed/c3/lus_clean.parquet')
 cols=['forests_ha','non_agricultural_uses_ha','barren_unculturable_ha','permanent_pasture_grazing_ha','misc_tree_crops_groves_ha','culturable_waste_ha','fallow_other_than_current_ha','current_fallow_ha','net_area_sown_ha']
 diff=(df[cols].sum(axis=1)-df.reporting_area_ha).abs()
 bad=df[diff>5]
 assert len(bad)==0, bad[['district_name','year','reporting_area_ha']].head().to_string()

def test_every_mappable_indicator_has_valid_choropleth_period():
 from api.app.services.indicators import registry,values_df
 iv=values_df()
 count=0
 for ind in registry():
  if not ind.get('mappable'): continue
  periods=sorted(iv[(iv.indicator_id==ind['indicator_id'])&iv.geo_id.str.startswith('AP-D-')].period_label.unique())
  assert periods, ind['indicator_id']
  d=choropleth(ind['indicator_id'],periods[0])
  assert len(d['features'])==13 and 'legend' in d and 'indicator' in d
  count+=1
 assert count>=10

def test_choropleth_2021_colours_13_districts():
 d=choropleth('lus_non_agri_share','2021')
 assert len(d['features'])==13
 assert sum(1 for f in d['features'] if f['properties']['value'] is not None)==13
 assert d['vintage_epoch']=='2014-13dist' and len(d['legend']['breaks'])==4
 with pytest.raises(HTTPException): choropleth('lus_non_agri_share','2022')

def test_cleaned_tables_feed_indicators_with_checked_values():
 iv=pd.read_parquet('data/processed/c3/indicator_value.parquet')
 def v(i,g,p): return float(iv[(iv.indicator_id==i)&(iv.geo_id==g)&(iv.period_label==p)].value.iloc[0])
 assert round(v('dilrmp_survey_final_promulgation_pct','AP-S-28','2026-12'),2)==44.81
 assert round(v('dilrmp_survey_final_promulgation_pct','IN','2026-12'),2)==5.41
 assert round(v('dilrmp_mrr_completed_pct','AP-S-28','2026-12'),2)==13.52
 assert round(v('forest_cover_isfr2019_pct','AP-S-28','2019'),2)==17.88
 assert round(v('forest_cover_isfr2019_pct','IN','2019'),2)==21.67
 assert 0<v('dilrmp_ror_female_owner_share_pct','AP-S-28','2026-12')<50
 ic=iv[iv.indicator_id.str.startswith('icrisat_ap_')]
 assert set(ic.geo_id)=={'AP-S-28'} and ic.period_label.astype(int).max()==2017
 wb=iv[iv.indicator_id.str.startswith('wb_')]
 assert set(wb.geo_id)=={'IN'} and wb.value.notna().all()

def test_aadhaar_and_unreliable_ror_link_columns_not_emitted():
 from api.app.services.indicators import registry
 ids=[r['indicator_id'] for r in registry()]
 assert not [i for i in ids if 'aadhaar' in i]
 assert not [i for i in ids if i.startswith('dilrmp_ror_linked')]

def test_forest_indicators_declared_not_comparable_and_guarded():
 from api.app.services.indicators import get_indicator
 lus=get_indicator('lus_forests_share')
 assert {'forest_cover_isfr2019_pct','wb_forest_area_pct'} <= set(lus['not_comparable_with'])
 with pytest.raises(HTTPException): guard('state_comparison',[get_indicator('lus_forests_share'),get_indicator('forest_cover_isfr2019_pct')])

def test_new_dashboard_panels_validate():
 c=client()
 for p in ['survey_progress','india_land_context','ap_crop_context']:
  rr=c.get('/api/v1/dashboard/panels/'+p); assert_schema(rr,'Panel')
  d=rr.json()['data']; assert d['indicators'] and any(t.get('y') and any(y is not None for y in t['y']) for t in d['figure']['data'])
