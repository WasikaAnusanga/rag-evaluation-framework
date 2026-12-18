"""Offline ranking tests plus native FAISS integration and artifact checks."""
import json
import numpy as np
import pytest
from src.retrieval import faiss_retriever as fr
from src.retrieval.semantic_embedder import sha256, MODEL_ID


class FakeIndex:
    def __init__(self, d): self.d = d
    def add(self, vectors): self.vectors = vectors.copy(); self.ntotal = len(vectors)
    def search(self, query, k):
        scores = query @ self.vectors.T
        # Reverse corpus order on exact ties to exercise our tie handling.
        order = np.lexsort((-np.arange(self.ntotal), -scores[0]))[:k]
        return scores[:, order], order[None, :]


@pytest.fixture
def mock_backend(monkeypatch):
    from types import SimpleNamespace
    monkeypatch.setattr(fr, '_faiss', lambda: SimpleNamespace(IndexFlatIP=FakeIndex))


@pytest.fixture
def corpus():
    return np.array([[1,0],[0,1],[1,0],[-1,0]], dtype=np.float32), [{'chunk_id':str(i),'document_id':'doc'} for i in range(4)]


def test_rank_and_cosine(mock_backend, corpus):
    r = fr.FaissRetriever(*corpus)
    hits = r.search_vector([0,2], 3)
    assert [h['chunk_id'] for h in hits] == ['1','0','2']
    assert [h['score'] for h in hits] == [1,0,0]
    assert [h['rank'] for h in hits] == [1,2,3]


def test_boundary_tie(mock_backend, corpus):
    r = fr.FaissRetriever(*corpus)
    assert r.search_vector([1,0],1)[0]['chunk_id'] == '0'


def test_large_k_and_negative_scores(mock_backend, corpus):
    hits = fr.FaissRetriever(*corpus).search_vector([1,0],100)
    assert len(hits)==4 and hits[-1]['score']==-1


def test_invalid_queries(mock_backend, corpus):
    r = fr.FaissRetriever(*corpus)
    for q in ([0,0],[1],[np.nan,0], [np.inf,0]):
        with pytest.raises(ValueError): r.search_vector(q)
    for k in (0, -1, True, 1.5):
        with pytest.raises(ValueError): r.search_vector([1,0], k)
    with pytest.raises(ValueError): r.search(' ')


def test_bad_corpus(mock_backend, corpus):
    v,c = corpus
    for invalid in (v.astype('float64'), v*2, v[:2], v*float('nan')):
        with pytest.raises(ValueError): fr.FaissRetriever(invalid,c)
    with pytest.raises(ValueError): fr.FaissRetriever(v,[c[0]]*4)


def test_query_embedding_and_timing(mock_backend, corpus):
    class Embedder:
        def embed_query(self, query):
            assert query == 'queue'
            return np.array([0,1],dtype=np.float32)
    r=fr.FaissRetriever(*corpus,embedder=Embedder())
    hits,timing=r.search_with_timing('queue',1)
    assert hits[0]['chunk_id']=='1'
    assert all(x>=0 for x in timing.values())
    assert r.search('queue',1)==hits


def test_native_faiss_exact_search(corpus):
    pytest.importorskip('faiss')
    v,c=corpus
    r=fr.FaissRetriever(v,c)
    hits=r.search_vector([1,1],4)
    np.testing.assert_allclose([h['score'] for h in hits],np.sort(v @ np.array([1,1])/np.sqrt(2))[::-1],atol=1e-6)


def make_artifacts(root):
    source=root/'data/processed/document_chunks.jsonl'; source.parent.mkdir(parents=True)
    chunks=[{'chunk_id':f'c{i}','document_id':'doc','module':'queue','python_version':'3.14','retrieval_text':'test'} for i in range(3)]
    source.write_text(''.join(json.dumps(c)+'\n' for c in chunks),encoding='utf-8')
    (source.parent/'chunk_manifest.json').write_text(json.dumps({'chunks_sha256':sha256(source),'total_chunks':3}),encoding='utf-8')
    out=root/'artifacts/embeddings';out.mkdir(parents=True)
    vectors=np.eye(384,dtype=np.float32)[:3]
    np.save(out/'document_embeddings.npy',vectors,allow_pickle=False)
    rows=[dict(c,row_index=i,content_tokens=1,covered_content_tokens=1,token_coverage=1.0,window_count=1,max_window_tokens=3,window_spans=[{'start':0,'end':1,'weight':1}]) for i,c in enumerate(chunks)]
    (out/'embedding_rows.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows),encoding='utf-8')
    m={'model_name':MODEL_ID,'model_revision':'a'*40,'normalized':True,'all_tokens_covered':True,'embedding_dimension':384,'total_chunks':3,'special_tokens':2,'max_seq_length':256,'content_token_capacity':254,'window_overlap_tokens':32,'source_chunks_sha256':sha256(source),'embeddings_sha256':sha256(out/'document_embeddings.npy'),'rows_sha256':sha256(out/'embedding_rows.jsonl')}
    (out/'embedding_manifest.json').write_text(json.dumps(m),encoding='utf-8')
    return vectors


def test_native_index_persistence(tmp_path):
    pytest.importorskip('faiss')
    v=make_artifacts(tmp_path)
    m=fr.build_faiss_index(tmp_path)
    assert m['roundtrip_verified']
    r=fr.FaissRetriever.load(tmp_path)
    assert r.search_vector(v[2],1)[0]['chunk_id']=='c2'


def test_native_index_tamper_detection(tmp_path):
    pytest.importorskip('faiss')
    make_artifacts(tmp_path)
    fr.build_faiss_index(tmp_path)
    path=tmp_path/'artifacts/indexes/semantic_faiss.index'
    path.write_bytes(path.read_bytes()+b'x')
    with pytest.raises(ValueError,match='changed'): fr.FaissRetriever.load(tmp_path)
