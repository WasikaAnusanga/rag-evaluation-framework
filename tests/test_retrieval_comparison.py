import pytest
from src.evaluation.retrieval_comparison import compare, outcome, winner, KS, METHODS, CATEGORIES
from src.evaluation.retrieval_metrics import evaluate_query


def sample():
    chunks=[{'chunk_id':f'c{i}','document_id':f'd{i}', 'block_spans':[{'block_id':f'b{i}','word_start':0,'word_end':2}]} for i in range(3)]
    qs=[];rows=[]
    for category in CATEGORIES:
        for i in range(3):
            qid=category+str(i); has=category!='unanswerable'
            q=dict(question_id=qid,category=category,split='dev',has_answer=has,relevant_chunk_ids=['c0','c1'] if has else [],relevant_document_ids=['d0','d1'] if has else [],evidence_groups=[{'group_id':f'g{j}','alternatives':[{'block_id':f'b{j}','word_start':0,'word_end':2}]} for j in range(2)] if has else [])
            qs.append(q)
            for m,j in zip(METHODS,[0,1]):
                for k in KS: rows.append(dict(method=m,split='dev',**evaluate_query(q,[chunks[j]],k)))
    return rows,qs,chunks


def test_winner():
    assert [winner(v) for v in [1,-1,0,None]]==['semantic_faiss','tfidf','tie','not_applicable']


def test_counts_and_nulls():
    p,s,f,u,c=compare(*sample())
    assert (len(p),len(s),len(f),len(u))==(480,200,96,48)
    assert p[p.category=='unanswerable'].tfidf.isna().all()
    assert set(s[s.category=='overall'].n_applicable)=={9}


def test_union_complementarity():
    _,_,_,u,_=compare(*sample())
    a=u[u.category!='unanswerable']
    assert (a.union_coverage==1).all() and (a.gain_over_best==.5).all()
    assert (a.union_chunks==2).all() and (a.jaccard_overlap==0).all()


def test_ties_and_failure_counts():
    _,s,f,_,c=compare(*sample())
    a=s[(s.category=='overall') & (s.metric=='evidence_coverage_at_k')]
    assert (a.ties==9).all() and (a.not_applicable==3).all()
    assert set(f.outcome)=={'partial_evidence','unanswerable_context_returned'}
    assert c.questions.sum()==96


def test_failure_classification():
    r=dict(has_answer=True,returned_chunks=1,relevant_documents_retrieved=0,relevant_chunks_retrieved=0,evidence_groups_covered=0,evidence_groups_total=2)
    assert outcome(r)=='document_miss'
    r['relevant_documents_retrieved']=1; assert outcome(r)=='passage_miss'
    r['relevant_chunks_retrieved']=1; assert outcome(r)=='no_complete_evidence_group'
    r['evidence_groups_covered']=1; assert outcome(r)=='partial_evidence'
    r['evidence_groups_covered']=2; assert outcome(r)=='complete_evidence'
    r.update(has_answer=False,returned_chunks=0); assert outcome(r)=='unanswerable_no_context'


def test_missing_pair_rejected():
    r,q,c=sample()
    with pytest.raises(ValueError,match='paired'): compare(r[:-1],q,c)


def test_final_test_rejected():
    r,q,c=sample();q[0]['split']='test'
    with pytest.raises(ValueError,match='development'): compare(r,q,c)


def test_invalid_metric_rejected():
    r,q,c=sample();r[0]['precision_at_k']=1.5
    with pytest.raises(ValueError,match='metric'): compare(r,q,c)
