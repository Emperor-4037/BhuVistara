import json,re
import pandas as pd
from api.app.config import DATA_ROOT, DATASETS_ROOT, PROCESSED_ROOT, STATE_GEO_ID, TARGET_CLASSES, RESEARCH_ROOT
from api.app.geo_ids import geo_id_for_district, validate_lus_mapping

OUT=PROCESSED_ROOT/'c3'
SHARE_IDS={'net_area_sown':'lus_net_sown_share','non_agricultural_uses':'lus_non_agri_share','fallow_total':'lus_fallow_share','forests':'lus_forests_share','other':'lus_other_share'}
IND={
'lus_net_sown_share':('Net area sown (share)','Net area sown divided by reporting area in the DES nine-fold land-use classification.','share','net_area_sown_ha','reporting_area_ha'),
'lus_non_agri_share':('Land under non-agricultural uses (share)','Area under non-agricultural uses divided by reporting area (DES nine-fold classification).','share','non_agricultural_uses_ha','reporting_area_ha'),
'lus_fallow_share':('Fallow land (share)','Total fallow land divided by reporting area in the DES nine-fold land-use classification.','share','fallow_land_total_ha','reporting_area_ha'),
'lus_forests_share':('Forest area (share)','Forest area divided by reporting area in the DES nine-fold land-use classification.','share','forests_ha','reporting_area_ha'),
'lus_other_share':('Other land-use categories (share)','Residual share after net sown, non-agricultural, fallow and forest shares.','share','residual_ha','reporting_area_ha'),
'lus_reporting_area_ha':('LUS reporting area','Geographical/reporting area used as denominator in DES nine-fold statistics.','ha','reporting_area_ha','district-year'),
'lus_cropping_intensity':('Cropping intensity','Total cropped area divided by net area sown, multiplied by 100.','percent','total_cropped_area_ha','net_area_sown_ha'),
'dilrmp_ror_computerised_pct':('RoR computerised','Share of villages with computerised textual Record of Rights in DILRMP MIS.','% of villages','computerised villages','villages in DILRMP MIS'),
'dilrmp_maps_digitised_pct':('Cadastral maps digitised','Share of cadastral maps/FMBs/Tippans digitised in DILRMP MIS.','% of maps','digitised maps','maps in DILRMP MIS'),
'dilrmp_ror_map_integration_pct':('Integration of RoR with cadastral maps','Share of villages whose textual Record of Rights is integrated with the cadastral map.','% of villages','villages linked','villages in DILRMP MIS'),
'dilrmp_registration_sro_computerised_pct':('SROs computerised','Share of Sub-Registrar Offices computerised in DILRMP MIS.','% of SROs','computerised SROs','SROs in DILRMP MIS'),
'dilrmp_villages_georeferenced_pct':('Villages georeferenced','Share of villages georeferenced in DILRMP MIS.','% of villages','georeferenced villages','villages in DILRMP MIS'),
'dilrmp_ulpin_villages_pct':('Villages with ULPIN','Share of villages with ULPIN assignment in DILRMP MIS.','% of villages','ULPIN villages','villages in DILRMP MIS'),
'dilrmp_parcels_georeferenced_pct':('Parcels fully georeferenced','Share of land parcels fully georeferenced, national DILRMP figure.','% of parcels','fully georeferenced parcels','land parcels'),
'dilrmp_cadastral_maps_georef_alt_pct':('Cadastral maps georeferenced, alternate denominator','Share of cadastral maps georeferenced using the alternate national denominator.','% of maps','georeferenced cadastral maps','alternate denominator'),
'wasteland_area_sqkm':('Wasteland area','Wasteland area by district in the OGD wasteland table.','sq km','wasteland area','district'),
'census_population':('Population, Census 2011','Census 2011 population for the 13 Andhra Pradesh parent districts.','persons','population','district'),
'census_households':('Households, Census 2011','Census 2011 households for the 13 Andhra Pradesh parent districts.','households','households','district'),
'census_cultivators':('Cultivator workers, Census 2011','Census 2011 cultivator workers.','persons','cultivator workers','district'),
'census_agricultural_workers':('Agricultural workers, Census 2011','Census 2011 agricultural workers.','persons','agricultural workers','district'),
'rainfall_normal_annual_mm':('Annual normal rainfall','Long-period normal annual rainfall, used only as confounder context.','mm','annual normal rainfall','district'),
'dilrmp_survey_drone_completed_pct':('Villages with drone survey completed','Share of villages with drone survey completed in the DILRMP survey/re-survey table.','% of villages','villages with drone survey completed','total villages'),
'dilrmp_survey_final_promulgation_pct':('Villages with final map promulgated','Share of villages whose final survey map has been promulgated in the DILRMP survey/re-survey table.','% of villages','villages with final promulgation','total villages'),
'dilrmp_survey_not_started_pct':('Villages where survey has not started','Share of villages where survey has not started in the DILRMP survey/re-survey table.','% of villages','villages with survey not started','total villages'),
'dilrmp_mrr_completed_pct':('Modern Record Rooms completed (all tehsils)','Completed Modern Record Rooms divided by all tehsils. The DILRMP summary table instead reports completion against sanctioned rooms only.','% of tehsils','completed modern record rooms','total tehsils'),
'dilrmp_ror_female_owner_share_pct':('Female share of land owners','Female land owners divided by male plus female land owners, over districts reporting gender data in the DILRMP RoR table.','% of land owners','female land owners','land owners with gender reported'),
'forest_cover_isfr2019_pct':('Forest cover, ISFR 2019','Canopy-based forest cover (very dense, moderately dense and open forest) divided by geographical area, India State of Forest Report 2019.','% of area','forest cover sq km','geographical area sq km'),
'wb_forest_area_pct':('Forest area, World Bank','Forest area as a share of national land area, World Bank/FAO definition.','% of land area','forest area sq km','land area'),
'wb_agricultural_land_pct':('Agricultural land, World Bank','Agricultural land as a share of national land area, World Bank/FAO definition.','% of land area','agricultural land sq km','land area'),
'wb_arable_land_pct':('Arable land, World Bank','Arable land as a share of national land area, World Bank/FAO definition.','% of land area','arable land hectares','land area'),
'wb_agricultural_irrigated_land_pct':('Irrigated agricultural land, World Bank','Irrigated land as a share of total agricultural land, World Bank/FAO definition.','% of agricultural land','irrigated agricultural land','agricultural land'),
'wb_rural_population_pct':('Rural population, World Bank','Rural population as a share of total population, World Bank definition.','% of population','rural population','total population'),
'icrisat_ap_rice_area_1000ha':('Rice area, Andhra Pradesh','Rice area summed over the 11 Andhra districts in the ICRISAT District Level Database.','1000 ha','rice area','district-year'),
'icrisat_ap_rice_yield_kg_ha':('Rice yield, Andhra Pradesh','Rice production divided by rice area, summed over the 11 Andhra districts in the ICRISAT District Level Database.','kg/ha','rice production','rice area'),
'icrisat_ap_groundnut_area_1000ha':('Groundnut area, Andhra Pradesh','Groundnut area summed over the 11 Andhra districts in the ICRISAT District Level Database.','1000 ha','groundnut area','district-year'),
'icrisat_ap_groundnut_yield_kg_ha':('Groundnut yield, Andhra Pradesh','Groundnut production divided by groundnut area, summed over the 11 Andhra districts in the ICRISAT District Level Database.','kg/ha','groundnut production','groundnut area'),
'icrisat_ap_cotton_area_1000ha':('Cotton area, Andhra Pradesh','Cotton area summed over the 11 Andhra districts in the ICRISAT District Level Database.','1000 ha','cotton area','district-year'),
'icrisat_ap_cotton_yield_kg_ha':('Cotton yield, Andhra Pradesh','Cotton production divided by cotton area, summed over the 11 Andhra districts in the ICRISAT District Level Database.','kg/ha','cotton production','cotton area'),
'asci_village_a_coverage_pct':('ASCI audit village A coverage','Observed coverage in ASCI village A; audit observation, not a statistical estimate.','%','observed covered units','audit village A units'),
'asci_village_b_coverage_pct':('ASCI audit village B coverage','Observed coverage in ASCI village B; audit observation, not a statistical estimate.','%','observed covered units','audit village B units')}

def table_geo(name): return 'AP-T-'+re.sub(r'[^a-z0-9]+','_',str(name).lower()).strip('_')
def value(ind,geo,period,v,status='reported',asof=None,basis='published',note='',vintage=''):
    y=str(period); isyr=y.isdigit()
    return {'indicator_id':ind,'geo_id':geo,'period_label':y,'period_start':f'{y}-07-01' if isyr else None,'period_end':f'{int(y)+1}-06-30' if isyr else None,'as_of_date':asof or (f'{y}-06-30' if isyr else '2026-12-01'),'as_of_basis':basis,'value':None if pd.isna(v) else float(v),'value_status':status,'note':note,'vintage_epoch':vintage}
def registry(ind,dataset_id,category='official',freq='annual',caveat='',notcomp=None,gaps=None,mappable=True,source=None):
    n,d,u,num,den=IND[ind]
    if source is None:
        source='team' if category=='audit' else 'imd' if ind.startswith('rainfall') else 'census_2011' if ind.startswith('census') else 'ogd_india' if ind.startswith('wasteland') else 'dilrmp_mis' if ind.startswith('dilrmp') or ind.startswith('svamitva') else 'des_ndap'
    return {'indicator_id':ind,'name':n,'definition':d,'unit':u,'numerator':num,'denominator':den,'category':category,'source_id':source,'dataset_id':dataset_id,'frequency':freq,'caveat':caveat,'not_comparable_with':notcomp or [],'gap_ref':gaps or [],'mappable':bool(mappable),'as_of':'','as_of_basis':''}
def shares_frame(df):
    out=pd.DataFrame({'year':df.year.astype(int),'reporting_area_ha':df.reporting_area_ha.astype(float)})
    den=df.reporting_area_ha.replace(0,pd.NA).astype(float); part=0
    cols={'net_area_sown':'net_area_sown_ha','non_agricultural_uses':'non_agricultural_uses_ha','fallow_total':'fallow_land_total_ha','forests':'forests_ha'}
    for t,c in cols.items(): out[t]=df[c].astype(float)/den; part=part+out[t].fillna(0)
    out['other']=(1-part).clip(lower=0) if False else (1-part).clip(lower=0)
    total=out[TARGET_CLASSES].sum(axis=1)
    for t in TARGET_CLASSES: out[t]=out[t]/total
    return out
def dataset_id(c1,token):
    return next((r['dataset_id'] for r in c1 if token in r['file_path'].lower().replace(chr(92),'/')), '')

def run():
    OUT.mkdir(parents=True,exist_ok=True)
    c1=json.loads((PROCESSED_ROOT/'c1'/'datasets.json').read_text(encoding='utf-8'))
    regs=[]; vals=[]; missing=[]
    # LUS: 2014+, fix spelling, map only parent-vintage years.
    raw=pd.read_csv(DATASETS_ROOT/'Datasets_Separated/01_AP_Nine_Fold_LUS/ap_nine_fold_lus_clean.csv')
    raw=raw[raw.year>=2014].copy(); raw['district_name']=raw.district_name.replace({'Visakhapatanam':'Visakhapatnam'})
    validate_lus_mapping(raw[raw.year.between(2014,2021)].district_name)
    raw['geo_id']=[geo_id_for_district(n) if y<=2021 else table_geo(n) for n,y in zip(raw.district_name,raw.year)]
    raw['vintage_epoch']=raw.year.map(lambda y:'2014-13dist' if y<=2021 else '2022-26dist')
    raw.to_parquet(OUT/'lus_clean.parquet',index=False)
    dsd=dataset_id(c1,'ap_nine_fold_lus_clean')
    for iid in list(SHARE_IDS.values())+['lus_reporting_area_ha','lus_cropping_intensity']:
        caveat='Land use (legal/administrative), not satellite land cover' if iid.endswith('_share') else ''
        nc=['lulc_built_area_sqkm'] if iid=='lus_non_agri_share' else ['forest_cover_isfr2019_pct','wb_forest_area_pct'] if iid=='lus_forests_share' else []
        regs.append(registry(iid,dsd,caveat=caveat,notcomp=nc,gaps=['G6'] if iid=='lus_non_agri_share' else []))
    sh=shares_frame(raw)
    for rr,ss in zip(raw.to_dict('records'),sh.to_dict('records')):
        note='reporting-area denominator jump year; compare levels cautiously' if rr['year'] in [2014,2019,2020] else ''
        for t,iid in SHARE_IDS.items(): vals.append(value(iid,rr['geo_id'],rr['year'],ss[t],'derived',note=note,vintage=rr['vintage_epoch']))
        vals.append(value('lus_reporting_area_ha',rr['geo_id'],rr['year'],rr['reporting_area_ha'],note=note,vintage=rr['vintage_epoch']))
        vals.append(value('lus_cropping_intensity',rr['geo_id'],rr['year'],rr['total_cropped_area_ha']/rr['net_area_sown_ha']*100 if rr['net_area_sown_ha'] else None,'derived',note=note,vintage=rr['vintage_epoch']))
    num=['reporting_area_ha','net_area_sown_ha','non_agricultural_uses_ha','fallow_land_total_ha','forests_ha','total_cropped_area_ha']
    st=raw.groupby('year',as_index=False)[num].sum(); stsh=shares_frame(st)
    for rr,ss in zip(st.to_dict('records'),stsh.to_dict('records')):
        for t,iid in SHARE_IDS.items(): vals.append(value(iid,STATE_GEO_ID,rr['year'],ss[t],'derived',vintage='state-total'))
        vals.append(value('lus_reporting_area_ha',STATE_GEO_ID,rr['year'],rr['reporting_area_ha'],vintage='state-total'))
        vals.append(value('lus_cropping_intensity',STATE_GEO_ID,rr['year'],rr['total_cropped_area_ha']/rr['net_area_sown_ha']*100,'derived',vintage='state-total'))
    # India context from the national LUS table, used only for state-comparison panels.
    ipath=DATASETS_ROOT/'Datasets_Separated/01_AP_Nine_Fold_LUS/india_nine_fold_lus_1998_2023.csv'
    if ipath.exists():
        nat=pd.read_csv(ipath)
        def colfind(part):
            return next(c for c in nat.columns if part.lower() in c.lower())
        nat['year']=nat['Year'].astype(str).str.extract(r'(20\d\d|19\d\d)').astype(int)
        nat=nat[nat.year>=2014]
        ren={'reporting_area_ha':colfind('Reporting Area For Land Use Statistics'),'forests_ha':colfind('Based On Forests'),'non_agricultural_uses_ha':colfind('Area Under Non-Agricultural Uses'),'fallow_land_total_ha':colfind('Includes Fallow Land  '),'net_area_sown_ha':colfind('Includes Net Area Sown'),'total_cropped_area_ha':colfind('Includes Cropped Area')}
        nat2=nat.rename(columns={v:k for k,v in ren.items()}).groupby('year',as_index=False)[list(ren)].sum()
        nsh=shares_frame(nat2)
        for rr,ss in zip(nat2.to_dict('records'),nsh.to_dict('records')):
            for t,iid in SHARE_IDS.items(): vals.append(value(iid,'IN',rr['year'],ss[t],'derived',vintage='india-district-sum'))
            vals.append(value('lus_cropping_intensity','IN',rr['year'],rr['total_cropped_area_ha']/rr['net_area_sown_ha']*100,'derived',vintage='india-district-sum'))
    else:
        missing.append('india_nine_fold_lus_1998_2023.csv')
    # DILRMP state/national. Never emit the Aadhaar integration column.
    ror=pd.read_csv(DATASETS_ROOT/'Datasets_Separated/01_Checklist_Aligned_2022/dilrmp_ror_2022.csv')
    snap=pd.read_csv(DATASETS_ROOT/'Raw_Datasets/01_Checklist_Aligned_2022/dilrmp_state_dashboard_snapshot.csv')
    ap=ror[ror['State/UT'].eq('ANDHRA PRADESH')].iloc[0]; indrow=ror[ror['State/UT'].eq('All India')].iloc[0]
    sap=snap[snap.name.eq('ANDHRA PRADESH')].iloc[0]
    dsd2=dataset_id(c1,'dilrmp_ror_2022.csv')
    cols={'dilrmp_ror_computerised_pct':'Computerization of Land Records (villages) (%)','dilrmp_maps_digitised_pct':'Digitization of Maps / FMBs / Tippans (%)','dilrmp_ror_map_integration_pct':'Integration of RoR with cadastral maps (%)','dilrmp_registration_sro_computerised_pct':'Computerization of Registration Process (SROs) (%)'}
    sn={'dilrmp_villages_georeferenced_pct':'villagesGeoreferencedPercent','dilrmp_ulpin_villages_pct':'villagesWithUlipnPercent'}
    for iid in list(cols)+list(sn): regs.append(registry(iid,dsd2,mappable=False,caveat='as_of is retrieval date; MIS publication date not confirmed'))
    for geo,row in [(STATE_GEO_ID,ap),('IN',indrow)]:
        for iid,c in cols.items(): vals.append(value(iid,geo,'2026-12',row[c],asof='2026-12-01',basis='retrieved'))
    for iid,c in sn.items(): vals.append(value(iid,STATE_GEO_ID,'2026-12',sap[c],asof='2026-12-01',basis='retrieved'))
    # Research figure: national progress and SVAMITVA stages, retaining per-row as_of.
    fig=pd.read_csv(RESEARCH_ROOT/'paper/figures/fig1_data.csv')
    for iid,item in [('dilrmp_parcels_georeferenced_pct','Parcels fully georeferenced'),('dilrmp_cadastral_maps_georef_alt_pct','Cadastral maps georeferenced (alt. denominator)')]:
        hit=fig[fig.item.eq(item)]
        if hit.empty: missing.append(item); continue
        row=hit.iloc[0]; nc=['dilrmp_cadastral_maps_georef_alt_pct'] if 'parcels' in iid else ['dilrmp_parcels_georeferenced_pct']
        regs.append(registry(iid,dataset_id(c1,'fig1_data'),mappable=False,caveat=str(row.note),notcomp=nc,gaps=['G1','G4']))
        vals.append(value(iid,'IN',str(row.as_of),row.value,asof=row.as_of,basis='published'))
    svmap={'Drone survey completed':'svamitva_drone_survey_villages','Village maps handed to States':'svamitva_maps_handed_villages','Ground verification by States':'svamitva_ground_verification_villages','Maps placed for objections/claims':'svamitva_objections_villages','Property cards generated':'svamitva_property_cards_villages'}
    for item,iid in svmap.items():
        IND[iid]=(item,'SVAMITVA stage: '+item+'.','villages','villages at stage','target villages')
        regs.append(registry(iid,dataset_id(c1,'fig1_data'),mappable=False,source='dilrmp_mis'))
        row=fig[(fig.panel=='B')&fig.item.eq(item)].iloc[0]; vals.append(value(iid,'IN',str(row.as_of),row.value,asof=row.as_of,basis='published'))
    apmap={'AP drone flying completed villages':'svamitva_ap_drone_flown_villages','AP villages with cards prepared':'svamitva_ap_cards_prepared_villages'}
    for item,iid in apmap.items():
        IND[iid]=(item,'SVAMITVA Andhra Pradesh stage: '+item+'.','villages','villages at stage','notified villages')
        regs.append(registry(iid,dataset_id(c1,'fig1_data'),mappable=False,source='dilrmp_mis'))
        row=fig[fig.item.eq(item)].iloc[0]; vals.append(value(iid,STATE_GEO_ID,str(row.as_of),row.value,asof=row.as_of,basis='published'))
    # ASCI endpoints are the explicit values in the authors' 88-51 formula.
    auth=pd.read_csv(RESEARCH_ROOT/'paper/figures/authors_calculations.csv')
    hit=auth[auth.name.str.contains('resurvey effect',case=False,na=False)]
    nums=[float(x) for x in re.findall(r'\d+(?:\.\d+)?',str(hit.iloc[0].formula))[:2]] if not hit.empty else []
    if len(nums)<2: missing.append('ASCI village A/B endpoint values')
    else:
        for iid,vv in zip(['asci_village_a_coverage_pct','asci_village_b_coverage_pct'],nums):
            regs.append(registry(iid,dataset_id(c1,'authors_calculations'),category='audit',freq='one-off',caveat='different villages, distinct measures, not a causal estimate',gaps=['G2'],mappable=False))
            vals.append(value(iid,STATE_GEO_ID,'2024',vv,asof='2024-12-31',note='different villages, distinct measures, not a causal estimate'))
    # Wasteland context; drop Total row.
    waste=pd.read_csv(DATASETS_ROOT/'Raw_Datasets/02_AP_Cleaned_Tabular/ap_wasteland_area_districts.csv')
    waste=waste[waste.name_of_the_district.ne('Total')]
    regs.append(registry('wasteland_area_sqkm',dataset_id(c1,'ap_wasteland_area_districts'),category='context',freq='one-off'))
    for r in waste.itertuples():
        try: gid=geo_id_for_district(r.name_of_the_district)
        except KeyError: continue
        vals.append(value('wasteland_area_sqkm',gid,'2005-06',r.year___2005_06,asof='2006-03-31',basis='reference_period',vintage='2014-13dist'))
        vals.append(value('wasteland_area_sqkm',gid,'2008-09',r.year___2008_09,asof='2009-03-31',basis='reference_period',vintage='2014-13dist'))
    # Census 2011 context; 13 AP rows only, no religion/caste indicators.
    cen=pd.read_csv(DATASETS_ROOT/'Raw_Datasets/02_AP_Cleaned_Tabular/ap_census_2011_districts.csv')
    cc={'census_population':'Population','census_households':'Households','census_cultivators':'Cultivator_Workers','census_agricultural_workers':'Agricultural_Workers'}
    for iid in cc: regs.append(registry(iid,dataset_id(c1,'ap_census_2011_districts'),category='context',freq='decennial'))
    for _,r in cen.iterrows():
        try: gid=geo_id_for_district(r['District name'])
        except KeyError: continue
        for iid,c in cc.items(): vals.append(value(iid,gid,'2011',r[c],asof='2011-03-31',basis='reference_period',vintage='2014-13dist'))
    # Rainfall normals context.
    rain=pd.read_csv(DATASETS_ROOT/'Raw_Datasets/02_AP_Cleaned_Tabular/ap_rainfall_normals.csv')
    regs.append(registry('rainfall_normal_annual_mm',dataset_id(c1,'ap_rainfall_normals'),category='context',freq='climatology',caveat='confounder context only; not a causal control'))
    for _,r in rain.iterrows():
        try: gid=geo_id_for_district(r.DISTRICT)
        except KeyError: continue
        vals.append(value('rainfall_normal_annual_mm',gid,'normal',r.ANNUAL,asof='2026-12-01',basis='retrieved',vintage='2014-13dist'))
    # Team-cleaned tables in data/cleaned Datasets: state DILRMP detail, ISFR forest cover, World Bank national land indicators, ICRISAT crops.
    CLEAN=DATA_ROOT/'cleaned Datasets'; SNAP=dict(asof='2026-12-01',basis='retrieved')
    def ap_and_india(iid,df,col,num,den,note,ds):
        r=df[df[col].eq('ANDHRA PRADESH')].iloc[0]
        regs.append(registry(iid,ds,mappable=False,freq='snapshot',source='dilrmp_mis',caveat=note+' as_of is retrieval date; MIS publication date not confirmed.'))
        vals.append(value(iid,STATE_GEO_ID,'2026-12',100*r[num]/r[den],'derived',note=note,**SNAP))
        vals.append(value(iid,'IN','2026-12',100*df[num].sum()/df[den].sum(),'derived',note=note+' India is the sum over all listed States/UTs.',**SNAP))
    sv=pd.read_csv(CLEAN/'cleaned_survey.csv'); dss=dataset_id(c1,'cleaned_survey')
    for iid,num in [('dilrmp_survey_drone_completed_pct','drone_completed_villages'),('dilrmp_survey_final_promulgation_pct','final_promulgation_villages'),('dilrmp_survey_not_started_pct','survey_not_started_villages')]:
        ap_and_india(iid,sv,'state',num,'total_villages','Counts of villages from the DILRMP survey/re-survey table.',dss)
    mrr=pd.read_csv(CLEAN/'dilrmp_mrr_cleaned.csv'); mrr['state_ut_raw']=mrr.state_ut_raw.str.upper()
    ap_and_india('dilrmp_mrr_completed_pct',mrr,'state_ut_raw','mrr_completed_of_total_cnt','total_tehsils','Denominator is all tehsils; the DILRMP summary table (Modern Record Room (Tehsil) %) reports completion against sanctioned rooms only.',dataset_id(c1,'ds_cleaned_mrr'))
    ror=pd.read_csv(CLEAN/'cleaned_ror.csv'); ror['owners_with_gender']=ror.male_land_owners+ror.female_land_owners
    apg=ror[ror.state.eq('ANDHRA PRADESH')].iloc[0]
    ap_and_india('dilrmp_ror_female_owner_share_pct',ror,'state','female_land_owners','owners_with_gender',f'Gender data reported by {int(apg.gender_data_districts)} of {int(apg.total_districts)} AP districts and {int(ror.gender_data_districts.sum())} of {int(ror.total_districts.sum())} districts nationally; not a share of all land owners.',dataset_id(c1,'cleaned_ror'))
    fc=pd.read_excel(CLEAN/'forest_cover_isfr2019_state_cleaned.xlsx',sheet_name='data'); dsf=dataset_id(c1,'forest_cover_isfr2019')
    regs.append(registry('forest_cover_isfr2019_pct',dsf,category='context',freq='periodic',source='fsi',mappable=False,caveat='Canopy-based forest cover from satellite assessment, not legal forest land; do not compare with DES forest land-use share',notcomp=['lus_forests_share','wb_forest_area_pct']))
    for geo,row in [(STATE_GEO_ID,fc[fc.state_key.eq('andhra_pradesh')].iloc[0]),('IN',fc[fc.is_aggregate_row].iloc[0])]:
        v=value('forest_cover_isfr2019_pct',geo,'2019',100*row.total_forest_sqkm/row.geographical_area_sqkm,'derived',asof='2019-12-31',basis='published',note=str(row.source_report)); v['period_start']=v['period_end']=None; vals.append(v)
    wb=pd.read_excel(CLEAN/'india_land_indicators_processed.xlsx'); dsw=dataset_id(c1,'india_land_indicators')
    for iid,col in [('wb_forest_area_pct','forest_area_pct'),('wb_agricultural_land_pct','agricultural_land_pct'),('wb_arable_land_pct','arable_land_pct'),('wb_agricultural_irrigated_land_pct','agricultural_irrigated_land_pct'),('wb_rural_population_pct','rural_population_pct')]:
        regs.append(registry(iid,dsw,category='context',source='worldbank',mappable=False,caveat='National series for India only; World Bank/FAO definitions differ from DES land use and ISFR forest cover.',notcomp=['lus_forests_share','forest_cover_isfr2019_pct'] if iid=='wb_forest_area_pct' else []))
        for r in wb.dropna(subset=[col]).itertuples():
            y=int(r.year); v=value(iid,'IN',y,getattr(r,col),'reported',asof=f'{y}-12-31',basis='published',vintage='india-national'); v['period_start']=f'{y}-01-01'; v['period_end']=f'{y}-12-31'; vals.append(v)
    ic=pd.read_excel(CLEAN/'ap_icrisat_dld_processed.xlsx'); dsi=dataset_id(c1,'ap_icrisat_dld')
    icn='Sum of 11 Andhra districts at 1966 boundaries (excludes Telangana); series ends 2017. Not comparable with the 13-district map.'
    for crop in ['rice','groundnut','cotton']:
        g=ic.groupby('year',as_index=False)[[f'{crop}_area_1000_ha',f'{crop}_production_1000_tons']].sum()
        regs.append(registry(f'icrisat_ap_{crop}_area_1000ha',dsi,category='context',source='icrisat',mappable=False,caveat=icn))
        regs.append(registry(f'icrisat_ap_{crop}_yield_kg_ha',dsi,category='context',source='icrisat',mappable=False,caveat=icn))
        for r in g.to_dict('records'):
            a,pr=r[f'{crop}_area_1000_ha'],r[f'{crop}_production_1000_tons']
            vals.append(value(f'icrisat_ap_{crop}_area_1000ha',STATE_GEO_ID,r['year'],a,'derived',vintage='1966-district-sum'))
            vals.append(value(f'icrisat_ap_{crop}_yield_kg_ha',STATE_GEO_ID,r['year'],pr/a*1000 if a else None,'derived',vintage='1966-district-sum'))
    iv=pd.DataFrame(vals); ir=pd.DataFrame(regs).drop_duplicates('indicator_id')
    latest=iv.groupby('indicator_id').as_of_date.max().to_dict(); basis=iv.groupby('indicator_id').as_of_basis.first().to_dict()
    ir['as_of']=ir.indicator_id.map(latest); ir['as_of_basis']=ir.indicator_id.map(basis)
    ir.to_csv(OUT/'indicator.csv',index=False); iv.to_parquet(OUT/'indicator_value.parquet',index=False)
    log='# C3 cleaning log\n\n- LUS restricted to year >= 2014.\n- Visakhapatanam spelling fixed.\n- 2014-2021 rows use 13 parent districts; 2022-2023 rows are table-only, vintage 2022-26dist, never rolled up.\n- Reporting-area jumps flagged in 2014, 2019 and 2020.\n- West Godavari 2022-23 forest NULLs are retained.\n- Aadhaar DILRMP columns are deliberately never emitted.\n- Team-cleaned tables in data/cleaned Datasets feed survey, record-room, gender, ISFR forest, World Bank and ICRISAT indicators; cleaned_ror ror_linked_* columns are not emitted because they contradict the DILRMP map-linkage figures.\n- ICRISAT crop series are state sums over 1966 district boundaries and are never mapped to the 13 districts.\n- Census religion/caste columns are deliberately never emitted.\n'
    if missing: log+='\n## Source values not found\n'+'\n'.join('- '+m for m in missing)+'\n'
    (OUT/'cleaning_log.md').write_text(log,encoding='utf-8')
    print({'indicators':len(ir),'values':len(iv),'missing':missing,'lus_rows':len(raw)})
if __name__=='__main__': run()
