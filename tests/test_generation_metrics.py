"""Offline unit tests for the generation evaluation rubric and review parser."""
import pytest
from src.evaluation.generation_metrics import evaluate_generation, parse_claims, ids, summarize


def case(category='fully_answerable',outcome='success',status='answered',citations=('S1',),sources=('S1','S2')):
    q=dict(question_id='D1',question='When?',category=category)
    parsed=outcome in ('success','contract_failure')
    r=dict(question_id='D1',question='When?',outcome=outcome,
           contract_pass={'success':True,'contract_failure':False}.get(outcome),
           response=dict(status=status,citations=list(citations),answer='A') if parsed else None,
           sources=[dict(source_id=x) for x in sources])
    v=dict(reviewed='1',review_notes='Reviewed against supplied text and reference.',
           relevant_source_ids='S1' if sources else 'NONE',
           claim_judgments='supported | Starts at 09:30 | S1' if parsed else 'NA',
           correctness_score='1' if parsed else 'NA')
    return q,r,v


def test_supported_answer():
    row,audit=evaluate_generation(*case())
    assert row['faithfulness']==row['citation_accuracy']==row['answer_correctness']==1
    assert row['context_relevance']==.5 and row['hallucinated_claim_rate']==0
    assert audit['claims'][0]['source_ids']==['S1']


def test_claim_level_hallucination():
    q,r,v=case();v['claim_judgments']+=' ;; unsupported | Fee $20 | no fee stated ;; contradicted | Starts at 10 | S1'
    row,_=evaluate_generation(q,r,v)
    assert row['faithfulness']==1/3 and row['hallucinated_claim_rate']==2/3 and row['hallucinated_response']==1


def test_correct_abstention_no_claims():
    q,r,v=case('unanswerable',status='insufficient_information',citations=())
    v.update(claim_judgments='NONE',relevant_source_ids='NONE')
    row,_=evaluate_generation(q,r,v)
    assert row['faithfulness'] is None and row['hallucinated_claim_rate'] is None and row['hallucinated_response']==0
    assert row['abstention_recall']==row['abstention_precision']==1 and row['answer_correctness']==1
    assert row['citation_accuracy'] is None


def test_empty_context_is_not_perfect_relevance():
    q,r,v=case('unanswerable',status='insufficient_information',citations=(),sources=())
    v['claim_judgments']='NONE';row,_=evaluate_generation(q,r,v)
    assert row['context_relevance'] is None and row['empty_context']==1


def test_api_error_not_hallucination():
    row,_=evaluate_generation(*case(outcome='api_error'))
    assert row['hallucinated_response'] is None and row['answer_correctness'] is None
    assert row['end_to_end_correctness']==0 and row['parsed_response']==0 and row['context_relevance']==.5


def test_invalid_response_not_hallucination():
    row,_=evaluate_generation(*case(outcome='invalid_response'))
    assert row['faithfulness'] is None and row['status_accuracy'] is None and row['contract_success']==0


def test_contract_failure_raw_and_deployed():
    row,_=evaluate_generation(*case(outcome='contract_failure',citations=('S1','S99')))
    assert row['citation_accuracy']==row['citation_validity']==.5 and row['answer_correctness']==1
    assert row['end_to_end_correctness']==0 and row['end_to_end_status_accuracy']==0


def test_citation_relevance_not_same_as_validity():
    row,_=evaluate_generation(*case(citations=('S2',)))
    assert row['citation_validity']==1 and row['citation_accuracy']==0 and row['claim_citation_coverage']==0


def test_status_error_separate_from_correctness():
    row,_=evaluate_generation(*case('conflicting'))
    assert row['status_accuracy']==0 and row['answer_correctness']==1


def test_over_abstention():
    q,r,v=case(status='insufficient_information',citations=());v.update(claim_judgments='NONE',correctness_score='0')
    row,_=evaluate_generation(q,r,v)
    assert row['over_abstention']==1 and row['abstention_precision']==0 and row['status_accuracy']==0


def test_invalid_review_and_claim_source():
    with pytest.raises(ValueError): parse_claims('supported | starts | S99',{'S1'})
    with pytest.raises(ValueError): parse_claims('contradicted | starts | NONE',{'S1'})
    with pytest.raises(ValueError): ids('S1;S1',{'S1'})
    q,r,v=case();v['reviewed']='0'
    with pytest.raises(ValueError): evaluate_generation(q,r,v)
    q,r,v=case();v['correctness_score']='0.7'
    with pytest.raises(ValueError): evaluate_generation(q,r,v)


def test_macro_pooled_denominators():
    a,_=evaluate_generation(*case());q,r,v=case();v['claim_judgments']='unsupported | A | absent ;; unsupported | B | absent';b,_=evaluate_generation(q,r,v)
    c,_=evaluate_generation(*case(outcome='api_error'));s=summarize([a,b,c])
    assert s['faithfulness']==.5 and s['faithfulness_n']==2 and s['pooled_faithfulness']==1/3
    assert s['hallucinated_response']==.5 and s['end_to_end_correctness']==2/3
