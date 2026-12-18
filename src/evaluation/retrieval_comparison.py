"""Step 11: paired development-only retrieval comparisons."""
from collections import Counter
import math
import pandas as pd
from src.evaluation.retrieval_metrics import METRIC_COLUMNS, evidence_group_coverage

METHODS = ('tfidf', 'semantic_faiss')
KS = (1, 3, 5, 10)
CATEGORIES = ('fully_answerable', 'partially_answerable', 'unanswerable', 'conflicting')
PRIMARY = 'evidence_coverage_at_k'


def outcome(row):
    if not row['has_answer']:
        return 'unanswerable_context_returned' if row['returned_chunks'] else 'unanswerable_no_context'
    if not row['relevant_documents_retrieved']:
        return 'document_miss'
    if not row['relevant_chunks_retrieved']:
        return 'passage_miss'
    if not row['evidence_groups_covered']:
        return 'no_complete_evidence_group'
    if row['evidence_groups_covered'] < row['evidence_groups_total']:
        return 'partial_evidence'
    return 'complete_evidence'


def winner(delta, tolerance=1e-12):
    if delta is None or pd.isna(delta):
        return 'not_applicable'
    return 'semantic_faiss' if delta > tolerance else 'tfidf' if delta < -tolerance else 'tie'


def compare(rows, questions, chunks):
    """Return paired metrics, summary, failure labels, union diagnostics, win counts.

    Union uses up to 2K distinct chunks, so is not an equal-budget comparison.
    """
    qmap = {q['question_id']: q for q in questions}
    cmap = {c['chunk_id']: c for c in chunks}
    if (len(questions) != 12 or len(qmap) != 12 or len(cmap) != len(chunks)
            or any(q['split'] != 'dev' for q in questions)
            or Counter(q['category'] for q in questions) != {c:3 for c in CATEGORIES}):
        raise ValueError('Expected balanced development questions and unique corpus IDs.')
    keyed = {(r['method'], r['question_id'], r['k']):r for r in rows}
    expected = {(m,q,k) for m in METHODS for q in qmap for k in KS}
    if len(rows) != len(expected) or set(keyed) != expected:
        raise ValueError('Missing or duplicate paired evaluation rows.')
    paired, failures, union = [], [], []
    for qid, q in qmap.items():
        for k in KS:
            a,b = (keyed[m,qid,k] for m in METHODS)
            for r in (a,b):
                if r['category'] != q['category'] or r['has_answer'] != q['has_answer'] or r.get('split') != 'dev':
                    raise ValueError('Question metadata mismatch.')
                failures.append(dict(question_id=qid, category=q['category'], method=r['method'], k=k,
                    outcome=outcome(r), missing_evidence_groups=';'.join(r['missing_evidence_groups'])))
                for metric in METRIC_COLUMNS:
                    v = r[metric]
                    if q['has_answer']:
                        if v is None or not math.isfinite(v) or not 0 <= v <= 1:
                            raise ValueError('Invalid applicable metric.')
                    elif v is not None:
                        raise ValueError('No-answer metrics must be null.')
                if len(r['retrieved_chunk_ids']) > k or len(set(r['retrieved_chunk_ids'])) != len(r['retrieved_chunk_ids']):
                    raise ValueError('Invalid retrieved chunk list.')
            for metric in METRIC_COLUMNS:
                av,bv = a[metric],b[metric]
                delta = bv-av if av is not None and bv is not None else None
                paired.append(dict(question_id=qid, category=q['category'], k=k, metric=metric,
                                   tfidf=av, semantic_faiss=bv, delta_faiss_minus_tfidf=delta, winner=winner(delta)))
            ids = list(dict.fromkeys(a['retrieved_chunk_ids'] + b['retrieved_chunk_ids']))
            overlap = set(a['retrieved_chunk_ids']) & set(b['retrieved_chunk_ids'])
            covered = evidence_group_coverage(q['evidence_groups'], [cmap[c] for c in ids])
            coverage = sum(covered.values())/len(covered) if covered else None
            best = max(a[PRIMARY],b[PRIMARY]) if q['has_answer'] else None
            if best is not None and coverage + 1e-12 < best:
                raise ValueError('Union coverage cannot be below individual coverage.')
            union.append(dict(question_id=qid, category=q['category'], k=k, union_chunks=len(ids), shared_chunks=len(overlap),
                jaccard_overlap=len(overlap)/len(ids) if ids else None,
                tfidf_coverage=a[PRIMARY], faiss_coverage=b[PRIMARY], union_coverage=coverage,
                gain_over_best=coverage-best if best is not None else None,
                union_complete=float(all(covered.values())) if covered else None))
    paired = pd.DataFrame(paired)
    failures = pd.DataFrame(failures)
    union = pd.DataFrame(union)
    summaries=[]
    for category in ('overall', *CATEGORIES):
        subset = paired if category == 'overall' else paired[paired.category == category]
        for (k,metric), g in subset.groupby(['k','metric'],sort=False):
            valid = g[g.winner != 'not_applicable']
            summaries.append(dict(category=category,k=k,metric=metric,n_applicable=len(valid),
                tfidf_mean=valid.tfidf.mean(),faiss_mean=valid.semantic_faiss.mean(),
                mean_delta=valid.delta_faiss_minus_tfidf.mean(),
                tfidf_wins=int((valid.winner=='tfidf').sum()),faiss_wins=int((valid.winner=='semantic_faiss').sum()),
                ties=int((valid.winner=='tie').sum()),not_applicable=len(g)-len(valid)))
    summary = pd.DataFrame(summaries)
    counts = failures.groupby(['method','k','category','outcome']).size().reset_index(name='questions')
    return paired, summary, failures, union, counts
