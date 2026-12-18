"""Step 10: score saved development rankings; does not run models or load test labels."""
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pandas as pd
from src.evaluation.retrieval_metrics import evaluate_query, macro_average, METRIC_COLUMNS

KS = (1, 3, 5, 10)
CATEGORIES = ('fully_answerable', 'partially_answerable', 'unanswerable', 'conflicting')
METHOD_FILES = {'tfidf': 'tfidf_development_rankings.jsonl',
                'semantic_faiss': 'faiss_development_rankings.jsonl'}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def validate_rankings(records, questions, chunks, method):
    qmap = {q['question_id']: q for q in questions}
    if len(records) != len(qmap) or {r['question_id'] for r in records} != set(qmap):
        raise ValueError(f'{method}: rankings must contain each development question exactly once.')
    for record in records:
        q = qmap[record['question_id']]
        if (record['question'] != q['question'] or record['category'] != q['category']
                or record['method'] != method or record['requested_k'] != max(KS)):
            raise ValueError(f'{method}: ranking metadata mismatch for {q["question_id"]}.')
        hits = record['results']
        if len(hits) > max(KS) or (method == 'semantic_faiss' and len(hits) != min(max(KS), len(chunks))):
            raise ValueError('Unexpected ranking length.')
        if len({h['chunk_id'] for h in hits}) != len(hits):
            raise ValueError('Duplicate retrieved chunk IDs.')
        scores = []
        for i, hit in enumerate(hits, 1):
            canonical = chunks[hit['chunk_id']]
            if hit['rank'] != i or any(hit.get(k) != v for k, v in canonical.items()):
                raise ValueError('Ranking content or source metadata differs from the corpus.')
            score = hit['score']
            if not math.isfinite(score) or not -1 <= score <= 1 or (method == 'tfidf' and score <= 0):
                raise ValueError('Invalid retrieval score.')
            scores.append(score)
        if scores != sorted(scores, reverse=True):
            raise ValueError('Scores are not ranked in descending order.')
    return {r['question_id']: r for r in records}


def evaluate(root=ROOT):
    root = Path(root)
    source = root/'data/processed/document_chunks.jsonl'
    dev_path = root/'data/evaluation/development_questions.jsonl'
    manifest = read_json(dev_path.parent/'evaluation_manifest.json')
    source_hash = sha256(source)
    if (manifest['status'] != 'reviewed' or sha256(dev_path) != manifest['output_hashes'][dev_path.name]
            or source_hash != manifest['fingerprints'][source.name]
            or source_hash != read_json(source.parent/'chunk_manifest.json')['chunks_sha256']):
        raise ValueError('Reviewed labels or corpus checksum mismatch.')
    questions = read_jsonl(dev_path)
    if (len(questions) != 12 or len({q['question_id'] for q in questions}) != 12
            or Counter(q['category'] for q in questions) != {c: 3 for c in CATEGORIES}
            or any(q['split'] != 'dev' or q['label_status'] != 'reviewed' for q in questions)):
        raise ValueError('Expected 12 reviewed, balanced development questions.')
    raw_chunks = read_jsonl(source)
    chunks = {c['chunk_id']: c for c in raw_chunks}
    doc_ids = {c['document_id'] for c in raw_chunks}
    if len(chunks) != len(raw_chunks):
        raise ValueError('Duplicate corpus chunk IDs.')
    for q in questions:
        if not set(q['relevant_chunk_ids']) <= set(chunks) or not set(q['relevant_document_ids']) <= doc_ids:
            raise ValueError('Ground-truth identifiers do not match corpus.')
        if q['has_answer'] != (q['category'] != 'unanswerable'):
            raise ValueError('Question answerability disagrees with category.')
        # Full corpus must cover every annotated evidence group.
        full = evaluate_query(q, raw_chunks, max(1, len(raw_chunks)))
        if q['has_answer'] and full['complete_evidence_at_k'] != 1:
            raise ValueError('Ground truth is not covered by the corpus.')
    prediction_dir = root/'outputs/predictions'
    metrics_dir = root/'outputs/metrics'
    metrics_dir.mkdir(parents=True, exist_ok=True)
    rows, hashes = [], {}
    for method, filename in METHOD_FILES.items():
        path = prediction_dir/filename
        records = validate_rankings(read_jsonl(path), questions, chunks, method)
        hashes[filename] = sha256(path)
        for q in questions:
            record = records[q['question_id']]
            for k in KS:
                rows.append(dict(method=method, split='dev', **evaluate_query(q, record['results'], k)))
    summaries = []
    for method in METHOD_FILES:
        for k in KS:
            for category in ('overall', *CATEGORIES):
                subset = [r for r in rows if r['method']==method and r['k']==k and (category=='overall' or r['category']==category)]
                summaries.append(dict(method=method, split='dev', k=k, category=category,
                    n_questions=len(subset), n_answerable=sum(r['has_answer'] for r in subset),
                    n_unanswerable=sum(not r['has_answer'] for r in subset),
                    **{m: macro_average(subset,m) for m in METRIC_COLUMNS},
                    no_answer_context_return_rate=macro_average(subset,'no_answer_context_returned'),
                    mean_returned_chunks=macro_average(subset,'returned_chunks')))
    per_query = pd.DataFrame(rows)
    summary = pd.DataFrame(summaries)
    per_query.to_csv(metrics_dir/'retrieval_development_per_question.csv', index=False)
    summary.to_csv(metrics_dir/'retrieval_development_summary.csv', index=False)
    no_answer = per_query.loc[~per_query['has_answer'], ['method','question_id','k','returned_chunks','top_score','no_answer_context_returned']]
    no_answer.to_csv(metrics_dir/'retrieval_development_unanswerable.csv', index=False)
    with (prediction_dir/'retrieval_development_evidence_diagnostics.jsonl').open('w',encoding='utf-8') as f:
        for row in rows:
            f.write(json.dumps(row,ensure_ascii=False,allow_nan=False)+'\n')
    info = dict(split='dev', questions=12, methods=list(METHOD_FILES), k_values=list(KS),
                per_question_rows=len(rows), summary_rows=len(summaries), source_chunks_sha256=source_hash,
                development_labels_sha256=sha256(dev_path), ranking_sha256=hashes,
                ranking_provenance='Saved Step 7/9 rankings; content validated against corpus; originating index hashes were not recorded in ranking files.',
                precision_denominator='requested K', document_precision_denominator='unique documents in top K chunks',
                no_answer_policy='exclude empty qrels from relevance/coverage metrics; report returned-context rate separately',
                mrr_scope='truncated at K', final_test_loaded=False)
    (metrics_dir/'retrieval_metrics_manifest.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
    print('RETRIEVAL METRICS EVALUATION SUCCESSFUL')
    print(f'Development questions: 12 | Methods: 2 | K: {list(KS)}')
    print(f'Per-question rows: {len(rows)} | Summary rows: {len(summaries)}')
    print('Final test questions not loaded.')
    return per_query, summary


if __name__ == '__main__':
    evaluate()
