"""Offline tests for failure diagnostics; no Gemini requests."""
import pytest
from scripts import diagnose_failures as d

def q(has=True):return {'has_answer':has}
def record(outcome='success',complete=0):
    return {'outcome':outcome,'source_count':2,'retrieval_metrics':{'complete_evidence_at_k':complete,'relevant_documents_retrieved':1,'relevant_chunks_retrieved':1,'evidence_groups_covered':int(bool(complete))}}
def metrics(score=1,status=1,parsed=1):
    return dict(parsed_response=parsed,source_count=2,relevant_source_count=1,answer_correctness=score if parsed else None,
        end_to_end_correctness=score if parsed else 0,status_accuracy=status if parsed else None,end_to_end_status_accuracy=status if parsed else 0,
        over_abstention=0 if parsed else None,unsupported_claims=0 if parsed else None,contradicted_claims=0 if parsed else None,
        citation_validity=1 if parsed else None,citation_accuracy=1 if parsed else None,claim_citation_coverage=1 if parsed else None)

def test_recovery_with_incomplete_evidence():
    assert d.correctness_diagnosis(q(),record(),metrics(0),record(complete=1),metrics())=='recovered_with_missing_evidence'

def test_recovery_without_evidence_gap():
    assert d.correctness_diagnosis(q(),record(complete=1),metrics(.5),record(complete=1),metrics())=='recovered_without_annotated_evidence_gap'

def test_persistence_improvement_and_regression():
    assert d.correctness_diagnosis(q(),record(),metrics(0),record(complete=1),metrics(0))=='persistent_substantive_error'
    assert d.correctness_diagnosis(q(),record(),metrics(0),record(complete=1),metrics(.5))=='improved_but_incomplete'
    assert d.correctness_diagnosis(q(),record(),metrics(),record(complete=1),metrics(.5))=='oracle_regression'

def test_status_independent_of_correctness():
    f=d.flags(q(),record(complete=1),metrics(status=0))
    assert f['status_error']==1 and f['substantive_error']==0 and f['incomplete_evidence']==0

def test_no_response_not_hallucination_or_abstention():
    r=record('api_error');g=metrics(parsed=0);f=d.flags(q(),r,g)
    assert f['api_failure']==1 and f['unsupported_claim'] is None and f['over_abstention'] is None and f['substantive_error'] is None
    assert d.correctness_diagnosis(q(),r,g,record(),metrics())=='execution_or_contract_limitation'

def test_unanswerable_undefined_and_context_exposure():
    g=metrics();g.update(over_abstention=None,citation_validity=None,citation_accuracy=None,claim_citation_coverage=None,relevant_source_count=0)
    f=d.flags(q(False),record(),g)
    assert f['incomplete_evidence'] is None and f['non_supporting_citation'] is None and f['irrelevant_context_exposure']==1
    assert d.retrieval_outcome(q(False),record())=='unanswerable_context_returned'

def test_multilabel_flags_and_transitions():
    g=metrics(.5,0);g.update(unsupported_claims=2,citation_accuracy=.5,claim_citation_coverage=.5,over_abstention=1)
    f=d.flags(q(),record(),g)
    assert all(f[k]==1 for k in ('substantive_error','status_error','unsupported_claim','non_supporting_citation','incomplete_claim_citation','incomplete_evidence','over_abstention'))
    assert [d.transition(a,b) for a,b in [(0,1),(1,0),(1,1)]]==['improved','degraded','unchanged']

def test_integrity_tamper(tmp_path):
    p=tmp_path/'data.txt';p.write_text('original');digest=d.ev.sha(p);d.verify_hashes(tmp_path,{'data.txt':digest});p.write_text('changed')
    with pytest.raises(ValueError,match='checksum'):d.verify_hashes(tmp_path,{'data.txt':digest})
