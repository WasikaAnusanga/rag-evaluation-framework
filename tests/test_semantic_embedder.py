"""Offline tests; no model download or API key required."""
import json
import numpy as np
import pytest
from src.retrieval.semantic_embedder import (token_windows,normalize_rows,aggregate_windows,SemanticEmbedder,load_embedding_artifacts,sha256)


def test_single_window():
    assert token_windows(list(range(4)),5,2)==[(0,4,4)]


def test_exact_boundary():
    assert token_windows(list(range(5)),5,2)==[(0,5,5)]


def test_overlapping_windows_cover_all_tokens():
    spans=token_windows(list(range(12)),5,2)
    assert spans==[(0,5,5),(3,8,3),(6,11,3),(9,12,1)]
    assert set().union(*(set(range(s,e)) for s,e,_ in spans))==set(range(12))
    assert sum(w for _,_,w in spans)==12


def test_invalid_windows():
    for capacity,overlap in [(0,0),(5,5),(5,-1)]:
        with pytest.raises(ValueError): token_windows([1],capacity,overlap)
    with pytest.raises(ValueError): token_windows([],5,2)


def test_normalization():
    v=normalize_rows([[3,4],[1,0]])
    assert v.dtype==np.float32
    np.testing.assert_allclose(v,[[.6,.8],[1,0]])
    for invalid in [[[0,0]],[[np.nan,1]]]:
        with pytest.raises(ValueError): normalize_rows(invalid)


def test_weighted_pooling():
    np.testing.assert_allclose(aggregate_windows([[1,0],[0,1]],[3,4]),[.6,.8])
    with pytest.raises(ValueError): aggregate_windows([[1,0],[0,1]],[1,0])


class FakeTokenizer:
    cls_token_id=101
    sep_token_id=102
    pad_token_id=0
    padding_side="right"
    def num_special_tokens_to_add(self,pair=False): return 2
    def __call__(self,texts,**kwargs):
        assert kwargs['truncation'] is False
        return {'input_ids':[[int(t) for t in text.split()] for text in texts]}


class FakeModel:
    tokenizer=FakeTokenizer()
    max_seq_length=7
    def eval(self): return self
    def get_embedding_dimension(self): return 2
    def __call__(self,batch):
        import torch
        assert batch['input_ids'].shape[1]<=self.max_seq_length
        assert batch['input_ids'].dtype == torch.long
        assert torch.all(batch['token_type_ids'] == 0)
        for ids, mask in zip(batch['input_ids'], batch['attention_mask']):
            n = int(mask.sum())
            assert ids[0] == 101 and ids[n-1] == 102
            assert torch.all(mask[:n] == 1) and torch.all(mask[n:] == 0)
            assert torch.all(ids[n:] == 0)
        v=(batch['input_ids']*batch['attention_mask']).sum(1).float()
        return {'sentence_embedding':torch.stack([v,torch.ones_like(v)*200],dim=1)}


def test_mock_inference_and_audit():
    embedder=SemanticEmbedder(model=FakeModel(),overlap=2)
    texts=['1 2','1 2 3 4 5 6 7 8 9 10 11 12','7']
    v,a=embedder.embed_texts(texts,batch_size=2)
    assert v.shape==(3,2)
    assert [x['window_count'] for x in a]==[1,4,1]
    assert [x['covered_content_tokens'] for x in a]==[2,12,1]
    assert all(x['max_window_tokens']<=7 for x in a)
    np.testing.assert_allclose(np.linalg.norm(v,axis=1),1,atol=1e-6)
    np.testing.assert_allclose(embedder.embed_query(texts[0]),v[0],atol=1e-6)
    with pytest.raises(ValueError): embedder.embed_texts([' '])


def test_artifact_integrity_and_alignment(tmp_path):
    p=tmp_path/'data/processed';p.mkdir(parents=True)
    e=tmp_path/'artifacts/embeddings';e.mkdir(parents=True)
    s=p/'document_chunks.jsonl';s.write_text(json.dumps({'chunk_id':'c1'})+'\n')
    (p/'chunk_manifest.json').write_text(json.dumps({'chunks_sha256':sha256(s)}))
    np.save(e/'document_embeddings.npy',np.array([[1,0]],dtype=np.float32))
    row={'chunk_id':'c1','row_index':0,'window_spans':[{'start':0,'end':3,'weight':3}], 'content_tokens':3,'covered_content_tokens':3,'token_coverage':1,'window_count':1,'max_window_tokens':5}
    r=e/'embedding_rows.jsonl';r.write_text(json.dumps(row)+'\n')
    m={'source_chunks_sha256':sha256(s),'embeddings_sha256':sha256(e/'document_embeddings.npy'),'rows_sha256':sha256(r),'embedding_dimension':2,'total_chunks':1,'max_seq_length':7,'special_tokens':2}
    manifest=e/'embedding_manifest.json';manifest.write_text(json.dumps(m))
    assert load_embedding_artifacts(tmp_path)[0].shape==(1,2)
    row['chunk_id']='wrong';r.write_text(json.dumps(row)+'\n')
    with pytest.raises(ValueError,match='checksum'): load_embedding_artifacts(tmp_path)
    m['rows_sha256']=sha256(r);manifest.write_text(json.dumps(m))
    with pytest.raises(ValueError,match='align'): load_embedding_artifacts(tmp_path)


def test_legacy_dimension_method():
    class LegacyModel(FakeModel):
        get_embedding_dimension = None
        def get_sentence_embedding_dimension(self): return 2
    embedder = SemanticEmbedder(model=LegacyModel(), overlap=2)
    assert embedder.dimension == 2
    assert embedder.embed_query('1 2').shape == (2,)
