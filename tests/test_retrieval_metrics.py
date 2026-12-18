import pytest
from src.evaluation.retrieval_metrics import evaluate_query, evidence_group_coverage, macro_average


def hit(cid, doc, a=0, b=4, block='b'):
    return dict(chunk_id=cid, document_id=doc, block_spans=[dict(block_id=block,word_start=a,word_end=b)])


def alt(a=0,b=4,block='b'):
    return dict(block_id=block,word_start=a,word_end=b)


def group(gid='g1', alternatives=None):
    return dict(group_id=gid, alternatives=alternatives if alternatives is not None else [alt()])


def q(ids=('c1','c2'), docs=('d1','d2'), groups=None):
    return dict(question_id='Q',category='fully_answerable' if ids else 'unanswerable',has_answer=bool(ids),
                relevant_chunk_ids=list(ids),relevant_document_ids=list(docs),evidence_groups=[group()] if groups is None else groups)


def test_known_precision_recall_rr():
    r=evaluate_query(q(),[hit('x','dx',block='x'),hit('c1','d1')],2)
    assert (r['precision_at_k'],r['recall_at_k'],r['mrr_at_k'],r['hit_rate_at_k']) == (.5,.5,.5,1)


def test_short_list_penalized():
    assert evaluate_query(q(),[hit('c1','d1')],5)['precision_at_k'] == .2


def test_no_hits():
    r=evaluate_query(q(),[],3)
    assert all(r[k]==0 for k in ['precision_at_k','recall_at_k','mrr_at_k','hit_rate_at_k','complete_evidence_at_k'])


def test_unanswerable_is_not_applicable():
    r=evaluate_query(q((),(),[]),[hit('x','dx')],1)
    assert r['precision_at_k'] is None and r['recall_at_k'] is None and r['evidence_coverage_at_k'] is None
    assert r['no_answer_context_returned']==1


def test_no_answer_empty_context():
    assert evaluate_query(q((),(),[]),[],1)['no_answer_context_returned']==0


def test_document_deduplication():
    r=evaluate_query(q(),[hit('x','dx'),hit('y','dx'),hit('c1','d1')],3)
    assert r['document_precision_at_k']==.5 and r['document_recall_at_k']==.5 and r['document_mrr_at_k']==.5


def test_joint_evidence_span():
    assert evidence_group_coverage([group()],[hit('a','d1',0,2),hit('b','d1',2,4)])=={'g1':True}


def test_gap_is_incomplete():
    assert evidence_group_coverage([group()],[hit('a','d1',0,1),hit('b','d1',2,4)])=={'g1':False}


def test_alternatives_are_or():
    assert evidence_group_coverage([group(alternatives=[alt(),alt(block='z')])],[hit('a','d1',block='z')])=={'g1':True}


def test_groups_are_and():
    r=evaluate_query(q(groups=[group(),group('g2',[alt(block='z')])]),[hit('c1','d1')],1)
    assert r['evidence_coverage_at_k']==.5 and r['complete_evidence_at_k']==0 and r['missing_evidence_groups']==['g2']


def test_invalid_ranking_and_k():
    with pytest.raises(ValueError): evaluate_query(q(),[],0)
    with pytest.raises(ValueError): evaluate_query(q(),[hit('a','d'),hit('a','d')],2)
    with pytest.raises(ValueError): evaluate_query(q(),[dict(hit('a','d'),rank=2)],1)


def test_macro_average_excludes_na():
    assert macro_average([{'m':1},{'m':0},{'m':None}],'m')==.5
    assert macro_average([{'m':None}],'m') is None
