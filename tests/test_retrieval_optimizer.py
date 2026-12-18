import pytest
from src.retrieval.retrieval_optimizer import (parameter_grid,filter_hits,reciprocal_rank_fusion,
    apply_configuration,select_configuration,optimise,OptimizedRetriever,CATEGORIES,validate_config)


def chunk(i):
    return dict(chunk_id=f'c{i}',document_id=f'd{i}',text=f'word {i}',
                block_spans=[dict(block_id=f'b{i}',word_start=0,word_end=2)])


def hits(ids,scores):
    return [dict(chunk(i),rank=r,score=s) for r,(i,s) in enumerate(zip(ids,scores),1)]


def fixture_data():
    chunks=[chunk(i) for i in range(4)]
    questions=[]
    for cat in CATEGORIES:
        for i in range(3):
            answer=cat!='unanswerable'
            questions.append(dict(question_id=f'{cat}{i}',question=f'{cat} {i}',category=cat,split='dev',
                label_status='reviewed',has_answer=answer,relevant_chunk_ids=['c0','c1'] if answer else [],
                relevant_document_ids=['d0','d1'] if answer else [],
                evidence_groups=[dict(group_id=f'g{j}',alternatives=[dict(block_id=f'b{j}',word_start=0,word_end=2)]) for j in (0,1)] if answer else []))
    rankings={m:{q['question_id']: hits(*(([0,2],[.9,.5]) if m=='tfidf' else ([1,3,2,0],[.8,.4,.3,.2]))) for q in questions} for m in ('tfidf','semantic_faiss')}
    return questions,rankings,chunks


def get_cfg(method,top_k,filter_i=0,constant=None):
    return next(c for c in parameter_grid() if c['method']==method and c['top_k']==top_k and c['variant_id'].endswith(f'f{filter_i}') and c['rrf_constant']==constant)


def test_grid():
    g=parameter_grid()
    assert len(g)==len({c['config_id'] for c in g})==48
    assert all(c['top_k']<=c['candidate_depth']==10 for c in g)
    assert {c['method'] for c in g}=={'tfidf','semantic_faiss','hybrid_rrf'}


def test_threshold_inclusive():
    h=hits([0,1,2],[.8,.25,.1])
    assert [r['chunk_id'] for r in filter_hits(h,.25)]==['c0','c1']
    assert len(filter_hits(h,None))==3
    assert filter_hits(h,.9)==[]


def test_rrf_formula():
    a=hits([0,1],[.9,.5]); b=hits([1,2],[.8,.3])
    r=reciprocal_rank_fusion(a,b,10,{'c0':0,'c1':1,'c2':2})
    assert [h['chunk_id'] for h in r]==['c1','c0','c2']
    assert r[0]['score']==pytest.approx(1/11+1/12)
    assert r[0]['source_ranks']=={'tfidf':2,'semantic_faiss':1}
    assert r[0]['source_scores']=={'tfidf':.5,'semantic_faiss':.8}


def test_rrf_ties_corpus_order():
    r=reciprocal_rank_fusion(hits([1],[.99]),hits([0],[.1]),60,{'c0':0,'c1':1})
    assert [h['chunk_id'] for h in r]==['c0','c1']


def test_equal_budget_and_empty_results():
    cfg=get_cfg('hybrid_rrf',1,2,60)
    order={'c0':0,'c1':1,'c2':2}
    assert len(apply_configuration(cfg,hits([0,1],[.8,.2]),hits([2],[.9]),order))==1
    assert apply_configuration(cfg,hits([0],[.01]),hits([1],[.01]),order)==[]


def test_selection_priorities():
    base=dict(evidence_coverage_at_k=.8,complete_evidence_at_k=.7,precision_at_k=.5,
              no_answer_context_return_rate=1,mean_context_words=200,method='tfidf',top_k=3,config_id='a')
    # Better coverage wins even with poorer precision.
    assert select_configuration([base,dict(base,evidence_coverage_at_k=.9,precision_at_k=.1,config_id='b')])['config_id']=='b'
    assert select_configuration([base,dict(base,top_k=1,config_id='b')])['config_id']=='b'
    assert select_configuration([base,dict(base,no_answer_context_return_rate=0,config_id='c')])['config_id']=='c'


def test_optimisation_records_and_selection():
    q,r,c=fixture_data()
    detail,summary,cfg,best=optimise(q,r,c)
    assert len(detail)==576 and len(summary)==240
    assert best['evidence_coverage_at_k']==1
    assert all(row['evidence_coverage_at_k'] is None for row in detail if not row['has_answer'])
    assert all(row['returned_chunks']<=row['top_k'] for row in detail)
    validate_config(cfg)


def test_final_test_rejected():
    q,r,c=fixture_data(); q[0]['split']='test'
    with pytest.raises(ValueError,match='development'): optimise(q,r,c)


def test_bad_rank_and_config_rejected():
    with pytest.raises(ValueError): filter_hits(hits([0,0],[.8,.7]),None)
    with pytest.raises(ValueError): filter_hits(hits([0,1],[.1,.8]),None)
    with pytest.raises(ValueError): filter_hits(hits([0],[float('nan')]),None)
    with pytest.raises(ValueError): validate_config(dict(parameter_grid()[0],top_k=99))


def test_runtime_matches_grid_and_freezes_k():
    q,r,c=fixture_data(); cfg=get_cfg('hybrid_rrf',3,0,60)
    class Dummy:
        def __init__(self,rows): self.rows=rows
        def search(self,query,top_k): return self.rows[:top_k]
    a,b=(r[m][q[0]['question_id']] for m in ('tfidf','semantic_faiss'))
    rt=OptimizedRetriever(cfg,{'tfidf':Dummy(a),'semantic_faiss':Dummy(b)},c)
    assert rt.search(q[0]['question'])==apply_configuration(cfg,a,b,{x['chunk_id']:i for i,x in enumerate(c)})
    with pytest.raises(ValueError,match='cannot be overridden'): rt.search('hello',top_k=5)
