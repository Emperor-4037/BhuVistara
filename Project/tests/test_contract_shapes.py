import jsonschema
import yaml
from fastapi.testclient import TestClient
from api.app.main import app

client = TestClient(app)
contract = yaml.safe_load(open("../api_contract.yaml", encoding="utf-8"))

def _openapi_nullable(node):
    if isinstance(node, dict):
        node = {k: _openapi_nullable(v) for k, v in node.items()}
        if node.pop("nullable", False) and "type" in node:
            node["type"] = [node["type"], "null"]
        return node
    if isinstance(node, list):
        return [_openapi_nullable(x) for x in node]
    return node

def schema(name):
    return _openapi_nullable({"$ref": f"#/components/schemas/{name}", "components": contract["components"]})

def test_health_validates_against_contract_schema():
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    jsonschema.validate(r.json(), schema("Health"))

def test_projection_run_result_shape_validates():
    r = client.post("/api/v1/projections/run", json={"geo_id": "AP-D-547", "target_class": "non_agricultural_uses", "horizon_end": 2028})
    assert r.status_code == 200
    jsonschema.validate(r.json()["data"], schema("RunResult"))
    jsonschema.validate(r.json()["guardrail"], schema("Guardrail"))

def test_envelope_required_keys():
    r = client.get("/api/v1/repository/documents")
    body = r.json()
    jsonschema.validate(body["meta"], schema("Meta"))
    jsonschema.validate(body["guardrail"], schema("Guardrail"))
