"""Generation metrics from independently reviewed claims and context, not an LLM judge."""
from __future__ import annotations
from collections import Counter
import math

EXPECTED_STATUS = {'fully_answerable':'answered','partially_answerable':'partially_answered',
                   'unanswerable':'insufficient_information','conflicting':'conflicting_information'}
OUTCOMES = {'success','contract_failure','invalid_response','api_error'}
REVIEW_FIELDS = ('relevant_source_ids','claim_judgments','correctness_score','review_notes','reviewed')


def ids(value, allowed):
    """Explicit NONE or semicolon-separated source IDs."""
    value = str(value).strip()
    if value == 'NONE': return set()
    result = [x.strip() for x in value.split(';')]
    if not value or any(not x for x in result) or len(set(result)) != len(result) or not set(result) <= set(allowed):
        raise ValueError('Use NONE or unique semicolon-separated supplied source IDs.')
    return set(result)


def parse_claims(value, allowed):
    """Each claim: verdict | claim text | source IDs (or unsupported reason)."""
    value = str(value).strip()
    if value == 'NONE': return []
    if not value: raise ValueError('Claim review is blank; use NONE only for no substantive claims.')
    result, seen = [], set()
    for line in value.replace(';;','\n').splitlines():
        if not line.strip(): continue
        parts = [p.strip() for p in line.split('|',2)]
        if len(parts) != 3 or any(not p for p in parts):
            raise ValueError('Each claim needs verdict | claim text | sources or reason.')
        verdict, claim, rationale = parts
        if verdict not in {'supported','unsupported','contradicted'}:
            raise ValueError('Invalid claim verdict.')
        if claim.casefold() in seen: raise ValueError('Duplicate claim text.')
        seen.add(claim.casefold())
        sources = ids(rationale, allowed) if verdict != 'unsupported' else set()
        if verdict != 'unsupported' and not sources:
            raise ValueError('Supported or contradicted claims require source IDs.')
        result.append(dict(verdict=verdict, claim=claim, source_ids=sorted(sources), rationale=rationale))
    if not result: raise ValueError('No claim labels found.')
    return result


def divide(n,d): return n/d if d else None


def evaluate_generation(question, record, review):
    """Evaluate raw parsed responses, also recording end-to-end deployed effectiveness."""
    if question['question_id'] != record['question_id'] or question['question'] != record['question']:
        raise ValueError('Question mismatch.')
    if question['category'] not in EXPECTED_STATUS or record['outcome'] not in OUTCOMES:
        raise ValueError('Unexpected category or outcome; previews are not predictions.')
    if str(review['reviewed']).strip() != '1' or not str(review['review_notes']).strip():
        raise ValueError('Explicit review approval and review notes are required.')
    sources = [s['source_id'] for s in record['sources']]
    if len(sources) != len(set(sources)): raise ValueError('Duplicate source IDs.')
    relevant = ids(review['relevant_source_ids'], sources)
    response = record.get('response')
    parsed = response is not None
    if parsed != (record['outcome'] in {'success','contract_failure'}):
        raise ValueError('Outcome and response availability disagree.')
    if record['contract_pass'] != ({'success':True,'contract_failure':False}.get(record['outcome'])):
        raise ValueError('Outcome and contract result disagree.')
    expected = EXPECTED_STATUS[question['category']]
    if parsed:
        status = response['status']
        if status not in EXPECTED_STATUS.values(): raise ValueError('Unknown response status.')
        cited = set(response['citations'])
        claims = parse_claims(review['claim_judgments'], sources)
        correctness = float(review['correctness_score'])
        if correctness not in (0,.5,1): raise ValueError('Correctness must be 0, 0.5 or 1.')
    else:
        if str(review['claim_judgments']).strip() != 'NA' or str(review['correctness_score']).strip() != 'NA':
            raise ValueError('For absent responses use NA for claims and correctness.')
        status, cited, claims, correctness = None, set(), [], None
    counts = Counter(c['verdict'] for c in claims)
    total = len(claims); supported = counts['supported']; bad = counts['unsupported']+counts['contradicted']
    supporting = set().union(*(set(c['source_ids']) for c in claims if c['verdict']=='supported'))
    useful_cites = cited & supporting
    covered_claims = sum(c['verdict']=='supported' and bool(cited & set(c['source_ids'])) for c in claims)
    abstains = status=='insufficient_information' if parsed else None
    unanswerable = question['category']=='unanswerable'
    metrics = dict(question_id=question['question_id'], category=question['category'],
        outcome=record['outcome'], expected_status=expected, response_status=status,
        parsed_response=int(parsed), contract_success=int(record['outcome']=='success'),
        source_count=len(sources), relevant_source_count=len(relevant), empty_context=int(not sources),
        context_relevance=divide(len(relevant),len(sources)),
        claim_count=total if parsed else None, supported_claims=supported if parsed else None,
        unsupported_claims=counts['unsupported'] if parsed else None,
        contradicted_claims=counts['contradicted'] if parsed else None,
        faithfulness=divide(supported,total), hallucinated_claim_rate=divide(bad,total),
        hallucinated_response=int(bad>0) if parsed else None,
        answer_correctness=correctness,
        end_to_end_correctness=correctness if record['outcome']=='success' else 0.,
        citation_count=len(cited) if parsed else None,
        valid_citation_count=len(cited & set(sources)) if parsed else None,
        supporting_citation_count=len(useful_cites) if parsed else None,
        citation_validity=divide(len(cited & set(sources)),len(cited)),
        citation_accuracy=divide(len(useful_cites),len(cited)),
        claim_citation_coverage=divide(covered_claims,supported),
        status_accuracy=int(status==expected) if parsed else None,
        end_to_end_status_accuracy=int(record['outcome']=='success' and status==expected),
        abstention=int(abstains) if parsed else None,
        abstention_recall=int(abstains) if parsed and unanswerable else None,
        abstention_precision=int(unanswerable) if abstains else None,
        over_abstention=int(abstains) if parsed and not unanswerable else None,
        evidence_coverage_at_k=(record.get('retrieval_metrics') or {}).get('evidence_coverage_at_k'))
    return metrics, dict(question_id=question['question_id'], relevant_source_ids=sorted(relevant),
        claims=claims, supporting_citation_ids=sorted(useful_cites), review_notes=review['review_notes'])


METRICS = ('parsed_response','contract_success','empty_context','context_relevance','faithfulness',
 'hallucinated_claim_rate','hallucinated_response','answer_correctness','end_to_end_correctness',
 'citation_validity','citation_accuracy','claim_citation_coverage','status_accuracy',
 'end_to_end_status_accuracy','abstention_recall','abstention_precision','over_abstention','evidence_coverage_at_k')


def summarize(rows):
    """Per-question macro averages and explicit applicable denominators; pooled claims separately."""
    result = {'n_questions':len(rows)}
    for metric in METRICS:
        vals = [r[metric] for r in rows if r[metric] is not None]
        if any(not math.isfinite(v) or not 0 <= v <= 1 for v in vals): raise ValueError('Invalid metric: '+metric)
        result[metric] = divide(sum(vals),len(vals)); result[metric+'_n'] = len(vals)
    total = sum(r['claim_count'] or 0 for r in rows)
    supported = sum(r['supported_claims'] or 0 for r in rows)
    bad = sum((r['unsupported_claims'] or 0)+(r['contradicted_claims'] or 0) for r in rows)
    result.update(total_claims=total, pooled_faithfulness=divide(supported,total),pooled_hallucinated_claim_rate=divide(bad,total))
    return result
