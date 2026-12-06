import yaml,jsonschema
from fastapi.testclient import TestClient
from api.app.main import app

def openapi_nullable(node):
    if isinstance(node,dict):
        node={k:openapi_nullable(v) for k,v in node.items()}
        if node.pop('nullable',False) and 'type' in node: node['type']=[node['type'],'null']
        return node
    if isinstance(node,list): return [openapi_nullable(x) for x in node]
    return node

def contract():
    return yaml.safe_load(open('../api_contract.yaml',encoding='utf-8'))

def assert_envelope(resp):
    assert resp.status_code in (200,201),resp.text
    body=resp.json()
    assert {'data','meta','guardrail'} <= set(body)
    assert 'as_of' in body['meta'] and 'sources' in body['meta'] and 'generated_at' in body['meta']
    assert 'warnings' in body['guardrail'] and 'abstained' in body['guardrail']
    return body

def assert_schema(resp,schema_name):
    c=contract(); body=assert_envelope(resp)
    sch={'$ref':'#/components/schemas/'+schema_name,'components':c['components']}
    jsonschema.validate(body['data'],openapi_nullable(sch))
    return body

def assert_projection_banner_present(body):
    assert 'guardrail' in body, 'projection response lacks guardrail'
    assert body['guardrail'].get('banner'), 'projection response lacks non-causal banner'

def client(): return TestClient(app)
