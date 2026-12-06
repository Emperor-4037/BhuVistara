from fastapi.testclient import TestClient
from api.app.main import app

client = TestClient(app)

def test_dataset_list_shape():
    r = client.get("/api/v1/repository/datasets")
    assert r.status_code == 200
    body = r.json()
    assert {"data", "meta", "guardrail"} <= set(body)
    assert {"total", "items"} <= set(body["data"])
    if body["data"]["items"]:
        row = body["data"]["items"][0]
        for key in ["dataset_id", "title", "source_id", "licence", "as_of_date", "as_of_basis", "retrieved_at", "sha256", "pii_status"]:
            assert key in row

def test_document_list_detail_shape():
    r = client.get("/api/v1/repository/documents")
    assert r.status_code == 200
    items = r.json()["data"]["items"]
    assert len(items) >= 16
    row = items[0]
    for key in ["doc_id", "title", "doc_type", "jurisdiction", "legal_status", "status_checked_on", "licence", "corpus_tier"]:
        assert key in row
    one = client.get(f"/api/v1/repository/documents/{row['doc_id']}")
    assert one.status_code == 200
    assert one.json()["data"]["doc_id"] == row["doc_id"]

def test_repository_404():
    assert client.get("/api/v1/repository/documents/no_such_doc").status_code == 404
