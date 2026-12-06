import json, subprocess, sys, time
from pathlib import Path
import httpx

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'eval'/'reports'
BASE='http://127.0.0.1:8123'
logfh=open(ROOT/'smoke2_uvicorn.log','w',encoding='utf-8')
proc=subprocess.Popen([sys.executable,'-m','uvicorn','api.app.main:app','--host','127.0.0.1','--port','8123'],cwd=ROOT,stdout=logfh,stderr=subprocess.STDOUT,text=True)
summary=[]
raw={}
try:
    deadline=time.time()+60
    while time.time()<deadline:
        try:
            r=httpx.get(BASE+'/api/v1/health',timeout=2)
            if r.status_code==200: break
        except Exception: pass
        if proc.poll() is not None: raise RuntimeError('uvicorn exited during startup')
        time.sleep(.5)
    else: raise RuntimeError('uvicorn health timeout')

    def rec(name,method,path,**kw):
        t=time.time()
        r=httpx.request(method,BASE+path,timeout=120,**kw)
        elapsed=time.time()-t
        ct=r.headers.get('content-type','')
        body=r.json() if 'json' in ct or path.endswith('/health') else {'content_type':ct,'bytes':len(r.content)}
        raw[name]=body
        item={'name':name,'status':r.status_code,'seconds':round(elapsed,3)}
        if isinstance(body,dict):
            item['keys']=list(body.keys())[:8]
            data=body.get('data')
            if isinstance(data,dict):
                if 'features' in data:
                    item['features']=len(data['features'])
                    item['coloured']=sum(1 for f in data['features'] if f.get('properties',{}).get('class') is not None)
                if 'rows' in data: item['rows']=len(data['rows'])
                if 'items' in data: item['items']=len(data['items'])
                if 'indicators' in data: item['indicators']=len(data['indicators'])
        summary.append(item)
        return body

    rec('health','GET','/api/v1/health')
    rec('repository_documents','GET','/api/v1/repository/documents?limit=2')
    ask=rec('search_ask','POST','/api/v1/search/ask',json={'question':'What is a standard holding under the AP Land Ceiling Act?','top_k':5})
    rec('search_retrieve','POST','/api/v1/search/retrieve',json={'query':'standard holding land ceiling','top_k':3})
    rec('indicators','GET','/api/v1/indicators?limit=5')
    rec('indicator_values','GET','/api/v1/indicators/lus_non_agri_share/values?geo_id=AP-S-28&period_from=2021&period_to=2021')
    for p in ['lus_trend','ror_map_linkage','svamitva_stages','field_audit','rainfall_context','state_comparison']:
        rec('panel_'+p,'GET','/api/v1/dashboard/panels/'+p+'?geo_id=AP-S-28')
    rec('geo_boundaries','GET','/api/v1/geo/boundaries?level=district')
    rec('choropleth_lus_non_agri_2021','GET','/api/v1/geo/choropleth?indicator_id=lus_non_agri_share&period=2021')
    rec('geo_layers','GET','/api/v1/geo/layers')
    rec('lulc_zonal_krishna','GET','/api/v1/geo/lulc/zonal?geo_id=AP-D-547&year_from=2021&year_to=2021')
    rec('lulc_agreement_krishna','GET','/api/v1/geo/lulc/agreement?geo_id=AP-D-547&year=2021')
    rec('projection_models','GET','/api/v1/projections/models')
    rec('projection_krishna','POST','/api/v1/projections/run',json={'geo_id':'AP-D-547','target_class':'non_agricultural_uses','horizon_end':2028,'model_id':'damped_trend_v1','scenario':{'annual_shift_pp':0.1,'shift_from':'net_area_sown'}})
finally:
    proc.terminate()
    try: proc.wait(timeout=10)
    except subprocess.TimeoutExpired: proc.kill()
    logfh.close()

for name,body in raw.items():
    (OUT/f'smoke2_{name}.json').write_text(json.dumps(body,indent=2),encoding='utf-8')
(OUT/'smoke2_summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
print(json.dumps(summary,indent=2))
print('uvicorn_rc',proc.returncode)
