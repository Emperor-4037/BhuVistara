from fastapi import HTTPException
from .indicators import get_indicator,get_values,public_indicator
from ..config import STATE_GEO_ID,FOCUS_DISTRICTS

MUST={'lus_trend','ror_map_linkage','svamitva_stages','field_audit'}
ALL=MUST|{'rainfall_context','state_comparison','survey_progress','india_land_context','ap_crop_context'}

def guard(panel_id,indicators):
    if len(indicators)<1: raise HTTPException(422,'panel has no indicators')
    missing=[x['indicator_id'] for x in indicators if not x.get('definition') or not x.get('unit') or not x.get('as_of')]
    if missing: raise HTTPException(422,'indicator missing definition/unit/as_of: '+','.join(missing))
    ids={x['indicator_id'] for x in indicators}
    for x in indicators:
        if set(x.get('not_comparable_with') or []) & ids: raise HTTPException(422,'panel combines not-comparable indicators on one axis')
        if x.get('category')=='audit' and panel_id!='field_audit': raise HTTPException(422,'audit indicators are only allowed in field_audit')

def valmap(indicator_id,geo_id=None):
    return get_values(indicator_id,geo_id=geo_id)['values']

def line_figure(indicator_ids,geo_id,title):
    traces=[]
    for iid in indicator_ids:
        vals=sorted(valmap(iid,geo_id),key=lambda x:x['period_label'])
        vals=[x for x in vals if x['geo_id']==geo_id and x['period_label'].isdigit()]
        traces.append({'type':'scatter','mode':'lines+markers','name':get_indicator(iid)['name'],'x':[x['period_label'] for x in vals],'y':[x['value'] for x in vals]})
    return {'data':traces,'layout':{'title':title,'yaxis':{'title':'share'}}}

def build_panel(panel_id,geo_id=None):
    if panel_id not in ALL: raise HTTPException(404,'unknown panel')
    geo_id=geo_id or STATE_GEO_ID
    inds=[]; notes=[]; gaps=[]
    if panel_id=='lus_trend':
        ids=['lus_net_sown_share','lus_non_agri_share','lus_fallow_share','lus_forests_share','lus_other_share']
        figure=line_figure(ids,geo_id,'Land-use shares over time'); inds=[public_indicator(get_indicator(x)) for x in ids]
        notes=['DES land use is administrative/legal classification, not satellite land cover.']
    elif panel_id=='ror_map_linkage':
        ids=['dilrmp_ror_computerised_pct','dilrmp_maps_digitised_pct','dilrmp_ror_map_integration_pct']
        labels=[get_indicator(x)['name'] for x in ids]; ap=[]; india=[]
        for x in ids:
            apv=[v['value'] for v in valmap(x,STATE_GEO_ID) if v['geo_id']==STATE_GEO_ID]; inv=[v['value'] for v in valmap(x,'IN') if v['geo_id']=='IN']
            ap.append(apv[-1] if apv else None); india.append(inv[-1] if inv else None)
        figure={'data':[{'type':'bar','name':'AP','x':labels,'y':ap},{'type':'bar','name':'India','x':labels,'y':india}],'layout':{'title':'Records computerised vs records linked to maps','yaxis':{'title':'%'}}}
        inds=[public_indicator(get_indicator(x)) for x in ids]; gaps=['G1','G4']; notes=['Digitisation and map linkage are different indicators; neither measures tenure security.']
    elif panel_id=='svamitva_stages':
        ids=['svamitva_drone_survey_villages','svamitva_maps_handed_villages','svamitva_ground_verification_villages','svamitva_objections_villages','svamitva_property_cards_villages']
        labels=[get_indicator(x)['name'] for x in ids]; y=[]
        for x in ids:
            vv=[v['value'] for v in valmap(x,'IN') if v['geo_id']=='IN']; y.append(vv[-1] if vv else None)
        figure={'data':[{'type':'bar','name':'India','x':labels,'y':y}],'layout':{'title':'SVAMITVA national implementation stages','yaxis':{'title':'villages'}}}
        inds=[public_indicator(get_indicator(x)) for x in ids]
    elif panel_id=='field_audit':
        ids=['asci_village_a_coverage_pct','asci_village_b_coverage_pct']; labels=[get_indicator(x)['name'] for x in ids]; y=[]
        for x in ids:
            vv=[v['value'] for v in valmap(x,STATE_GEO_ID)]; y.append(vv[-1] if vv else None)
        figure={'data':[{'type':'bar','x':labels,'y':y}],'layout':{'title':'ASCI field-audit coverage observations','yaxis':{'title':'%'}}}
        inds=[public_indicator(get_indicator(x)) for x in ids]; gaps=['G2']; notes=['Audit values describe different villages/measures and are descriptive, not causal.']
    elif panel_id=='rainfall_context':
        ids=['rainfall_normal_annual_mm']; vals=valmap(ids[0],geo_id); vals=[v for v in vals if v['geo_id']==geo_id]
        figure={'data':[{'type':'bar','x':['annual normal'], 'y':[vals[-1]['value'] if vals else None]}],'layout':{'title':'Rainfall normal context','yaxis':{'title':'mm'}}}
        inds=[public_indicator(get_indicator(ids[0]))]; notes=['Rainfall is confounder context only; not a causal control.']
    elif panel_id=='survey_progress':
        ids=['dilrmp_survey_drone_completed_pct','dilrmp_survey_final_promulgation_pct','dilrmp_survey_not_started_pct','dilrmp_mrr_completed_pct','dilrmp_ror_female_owner_share_pct']
        labels=[get_indicator(x)['name'] for x in ids]; ap=[]; india=[]
        for x in ids:
            apv=[v['value'] for v in valmap(x,STATE_GEO_ID) if v['geo_id']==STATE_GEO_ID]; inv=[v['value'] for v in valmap(x,'IN') if v['geo_id']=='IN']
            ap.append(apv[-1] if apv else None); india.append(inv[-1] if inv else None)
        figure={'data':[{'type':'bar','name':'AP','x':labels,'y':ap},{'type':'bar','name':'India','x':labels,'y':india}],'layout':{'title':'Survey, record-room and ownership indicators: AP vs India','yaxis':{'title':'%'}}}
        inds=[public_indicator(get_indicator(x)) for x in ids]; notes=['Denominators differ by bar (villages, tehsils, land owners); read each against its own definition.','Female share covers only districts reporting gender data, not all land owners.','Modern Record Rooms are shown against all tehsils; the DILRMP summary table uses sanctioned rooms.']
    elif panel_id=='india_land_context':
        ids=['wb_forest_area_pct','wb_agricultural_land_pct','wb_arable_land_pct']
        figure=line_figure(ids,'IN','India land-area shares, World Bank'); figure['layout']['yaxis']['title']='% of land area'
        inds=[public_indicator(get_indicator(x)) for x in ids]; notes=['National series only; World Bank/FAO definitions differ from DES land use and ISFR forest cover.']
    elif panel_id=='ap_crop_context':
        ids=['icrisat_ap_rice_area_1000ha','icrisat_ap_groundnut_area_1000ha','icrisat_ap_cotton_area_1000ha']
        figure=line_figure(ids,STATE_GEO_ID,'Andhra Pradesh crop area, ICRISAT'); figure['layout']['yaxis']['title']='1000 ha'
        inds=[public_indicator(get_indicator(x)) for x in ids]; notes=['State sum over 11 districts at 1966 boundaries (excludes Telangana); series ends in 2017.','Crop area is context for land-use change, not a measure of land governance.']
    else:
        ids=['lus_non_agri_share','lus_net_sown_share']
        labels=[get_indicator(x)['name'] for x in ids]; ap=[]; india=[]
        for x in ids:
            vv=[v for v in valmap(x,geo_id) if v['geo_id']==geo_id and v['period_label']=='2021']; ap.append(vv[-1]['value'] if vv else None)
            inv=[v for v in valmap(x,'IN') if v['geo_id']=='IN' and v['period_label']=='2021']; india.append(inv[-1]['value'] if inv else None)
        figure={'data':[{'type':'bar','name':'AP','x':labels,'y':ap},{'type':'bar','name':'India','x':labels,'y':india}],'layout':{'title':'State comparison','yaxis':{'title':'share'}}}
        inds=[public_indicator(get_indicator(x)) for x in ids]; gaps=['G6']; notes=['India comparison is a sum of national district-level LUS rows; use as context, not causal evidence.']
    guard(panel_id,inds)
    latest=max([x.get('as_of') or '' for x in inds])
    return {'panel_id':panel_id,'title':figure['layout']['title'],'figure':figure,'indicators':inds,'gap_refs':sorted(set(gaps)),'notes':notes},latest
