from fastapi.testclient import TestClient
from api.app.main import app
import api.app.routers.search as search_router

def test_sse_emits_verified_sentences_then_final(monkeypatch):
 def fake_ask(question,filters=None,top_k=5):
  return {'answer':[{'text':'verified [1]','citations':['c1'],'support_score':.9}],'citations':[],'dropped_sentences':0},[],None
 monkeypatch.setattr(search_router,'ask',fake_ask)
 c=TestClient(app)
 r=c.post('/api/v1/search/ask',json={'question':'What does the Act say?'},headers={'accept':'text/event-stream'})
 assert r.status_code==200 and 'text/event-stream' in r.headers['content-type']
 assert 'event: sentence' in r.text and 'verified' in r.text
 assert r.text.rstrip().endswith('}') and 'event: final' in r.text

def test_rrf_hybrid_candidates_order(monkeypatch):
 import api.app.services.rag.retrieve as rr
 monkeypatch.setattr(rr,'dense_search',lambda q,filters=None,limit=20:[{'chunk_id':'dense1','text':'a'},{'chunk_id':'shared','text':'b'}])
 monkeypatch.setattr(rr,'bm25_search',lambda q,filters=None,limit=20:[{'chunk_id':'shared','text':'b'},{'chunk_id':'lex','text':'c'}])
 rows=rr.hybrid_candidates('q')
 assert rows[0]['chunk_id']=='shared'
 assert {x['chunk_id'] for x in rows}=={'dense1','shared','lex'}
