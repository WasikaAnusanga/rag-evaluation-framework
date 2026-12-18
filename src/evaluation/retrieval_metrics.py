"""Step 10: deterministic retrieval metrics for independently reviewed qrels."""
from collections import defaultdict
import math

METRIC_COLUMNS = (
    'precision_at_k', 'recall_at_k', 'mrr_at_k', 'hit_rate_at_k',
    'document_precision_at_k', 'document_recall_at_k', 'document_mrr_at_k',
    'document_hit_rate_at_k', 'evidence_coverage_at_k', 'complete_evidence_at_k',
)


def _rank_metrics(ids, relevant, denominator):
    relevant = set(relevant)
    if not relevant:
        return (None,) * 4
    hits = [i for i, item in enumerate(ids, 1) if item in relevant]
    return (len(hits) / denominator if denominator else 0.0,
            len(hits) / len(relevant), 1.0 / hits[0] if hits else 0.0,
            float(bool(hits)))


def evidence_group_coverage(groups, chunks):
    """An evidence group passes if any alternative's full word range is covered.

    Multiple retrieved chunks can jointly cover an alternative. Groups are AND,
    alternatives are OR. Word bounds are zero-based, end-exclusive.
    """
    covered = defaultdict(set)
    for chunk in chunks:
        for span in chunk['block_spans']:
            a, b = span['word_start'], span['word_end']
            if type(a) is not int or type(b) is not int or not 0 <= a < b:
                raise ValueError('Invalid chunk evidence span.')
            covered[span['block_id']].update(range(a, b))
    result = {}
    for group in groups:
        gid = group['group_id']
        if gid in result or not group['alternatives']:
            raise ValueError('Duplicate or empty evidence group.')
        satisfied = False
        for alt in group['alternatives']:
            a, b = alt['word_start'], alt['word_end']
            if type(a) is not int or type(b) is not int or not 0 <= a < b:
                raise ValueError('Invalid ground-truth evidence span.')
            satisfied |= all(i in covered[alt['block_id']] for i in range(a, b))
        result[gid] = satisfied
    return result


def evaluate_query(question, ranked_chunks, k):
    """Evaluate the first K chunk results; no-answer qrels are not scored.

    Chunk precision denominator is requested K (missing slots count as misses).
    Document precision uses unique documents in those K chunks; document RR
    uses the deduplicated document order. None means not applicable, never zero.
    """
    if type(k) is not int or k < 1:
        raise ValueError('K must be a positive integer.')
    ids = [c['chunk_id'] for c in ranked_chunks]
    if len(ids) != len(set(ids)):
        raise ValueError('Duplicate retrieved chunk IDs.')
    if any(c.get('rank', i) != i for i, c in enumerate(ranked_chunks, 1)):
        raise ValueError('Ranks must be consecutive and start at one.')
    relevant = set(question['relevant_chunk_ids'])
    relevant_docs = set(question['relevant_document_ids'])
    groups = question['evidence_groups']
    if not (bool(relevant) == bool(relevant_docs) == bool(groups) == question['has_answer']):
        raise ValueError('Inconsistent ground truth.')
    selected = ranked_chunks[:k]
    selected_ids = ids[:k]
    docs = list(dict.fromkeys(c['document_id'] for c in selected))
    cp, cr, rr, hit = _rank_metrics(selected_ids, relevant, k)
    dp, dr, drr, dhit = _rank_metrics(docs, relevant_docs, len(docs))
    coverage = evidence_group_coverage(groups, selected)
    n_covered = sum(coverage.values())
    return dict(question_id=question['question_id'], category=question['category'],
                k=k, has_answer=question['has_answer'], returned_chunks=len(selected),
                unique_documents=len(docs), relevant_chunks_total=len(relevant),
                relevant_chunks_retrieved=len(set(selected_ids) & relevant),
                relevant_documents_total=len(relevant_docs),
                relevant_documents_retrieved=len(set(docs) & relevant_docs),
                precision_at_k=cp, recall_at_k=cr, mrr_at_k=rr, hit_rate_at_k=hit,
                document_precision_at_k=dp, document_recall_at_k=dr,
                document_mrr_at_k=drr, document_hit_rate_at_k=dhit,
                evidence_groups_total=len(groups), evidence_groups_covered=n_covered,
                evidence_coverage_at_k=n_covered / len(groups) if groups else None,
                complete_evidence_at_k=float(n_covered == len(groups)) if groups else None,
                missing_evidence_groups=[gid for gid, ok in coverage.items() if not ok],
                retrieved_chunk_ids=selected_ids, retrieved_document_ids=docs,
                matched_document_ids=[d for d in docs if d in relevant_docs],
                no_answer_context_returned=float(bool(selected)) if not groups else None,
                top_score=float(selected[0]['score']) if selected and 'score' in selected[0] else None)


def macro_average(rows, metric):
    """Mean over applicable questions; an empty applicable set returns None."""
    values = [r[metric] for r in rows if r[metric] is not None]
    if any(not math.isfinite(v) for v in values):
        raise ValueError('Nonfinite metric value.')
    return sum(values)/len(values) if values else None
