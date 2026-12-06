import json, logging, sys, time
from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic_settings import BaseSettings, SettingsConfigDict

from .config import LLM_PROVIDER, PROCESSED_ROOT
from .routers import repository, search, projections, indicators, dashboard, geo

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    app_name: str = 'BhuVistara Prototype API'
    cors_origins: str = '*'
    log_level: str = 'INFO'

settings=Settings()
class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({'ts':self.formatTime(record),'level':record.levelname,'logger':record.name,'message':record.getMessage()})
handler=logging.StreamHandler(sys.stdout); handler.setFormatter(JsonFormatter())
root=logging.getLogger(); root.handlers[:]=[handler]; root.setLevel(getattr(logging,settings.log_level.upper(),logging.INFO))

app=FastAPI(title=settings.app_name,version='0.2.0')
origins=[x.strip() for x in settings.cors_origins.split(',')]
app.add_middleware(CORSMiddleware,allow_origins=origins,allow_credentials=True,allow_methods=['*'],allow_headers=['*'])
app.include_router(repository.router,prefix='/api/v1/repository',tags=['C1-repository'])
app.include_router(search.router,prefix='/api/v1/search',tags=['C2-search'])
app.include_router(indicators.router,prefix='/api/v1/indicators',tags=['C3-indicators'])
app.include_router(dashboard.router,prefix='/api/v1/dashboard',tags=['C3-dashboard'])
app.include_router(geo.router,prefix='/api/v1/geo',tags=['C4-geo'])
app.include_router(projections.router,prefix='/api/v1/projections',tags=['C5-projections'])

@app.middleware('http')
async def access_log(request:Request,call_next):
    start=time.perf_counter(); resp=await call_next(request)
    logging.getLogger('api.access').info('%s %s %s %.1fms',request.method,request.url.path,resp.status_code,(time.perf_counter()-start)*1000)
    return resp

def _projection_banner_if_needed(request:Request):
    if request.url.path.startswith('/api/v1/projections'):
        geo='state' if 'AP-S-28' in str(request.url) else 'district'
        return projections.banner_text(geo)
    return None

def error_payload(code,detail,request):
    payload={'error':code,'detail':str(detail)}
    banner=_projection_banner_if_needed(request)
    if banner: payload['guardrail']={'banner':banner,'warnings':['Horizon capped at 2030.'],'abstained':False}
    return payload

@app.exception_handler(HTTPException)
async def http_error(request:Request,exc:HTTPException):
    return JSONResponse(status_code=exc.status_code,content=error_payload(str(exc.status_code),exc.detail,request))
@app.exception_handler(RequestValidationError)
async def validation_error(request:Request,exc:RequestValidationError):
    return JSONResponse(status_code=422,content=error_payload('validation_error',exc.errors(),request))

@app.get('/api/v1/health')
def health():
    qdrant_status='down'
    try:
        from .services.rag.service import get_qdrant
        get_qdrant().get_collections(); qdrant_status='ok'
    except Exception: pass
    version='not_seeded'
    try:
        p=PROCESSED_ROOT/'c1'/'datasets.json'
        if p.exists():
            rows=json.loads(p.read_text(encoding='utf-8'))
            version=max((r.get('retrieved_at','') for r in rows),default='seeded') or 'seeded'
    except Exception: pass
    return {'status':'ok','db':'not_configured','qdrant':qdrant_status,'llm':LLM_PROVIDER,'data_version':version}
