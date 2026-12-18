"""Step 11: analyse validated saved development rankings, without model inference."""
import hashlib
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pandas as pd
from scripts.evaluate_retrieval import evaluate, read_jsonl, read_json, METHOD_FILES
from src.evaluation.retrieval_comparison import compare, METHODS


def run(root=ROOT):
    root=Path(root)
    # Recompute Step 10 metrics from the original saved rankings and reviewed labels.
    per_query, _ = evaluate(root)
    metrics=root/'outputs/metrics'
    predictions=root/'outputs/predictions'
    questions=read_jsonl(root/'data/evaluation/development_questions.jsonl')
    chunks=read_jsonl(root/'data/processed/document_chunks.jsonl')
    rows=read_jsonl(predictions/'retrieval_development_evidence_diagnostics.jsonl')
    paired, summary, failures, union, counts=compare(rows,questions,chunks)
    latency=[]
    for method,filename in METHOD_FILES.items():
        for record in read_jsonl(predictions/filename):
            latency.append(dict(method=method,question_id=record['question_id'],category=record['category'],
                latency_ms=record['latency_ms'],embedding_ms=record.get('embedding_ms'),search_ms=record.get('search_ms')))
    latency=pd.DataFrame(latency)
    if not latency.latency_ms.map(lambda x: pd.notna(x) and 0<=x<float('inf')).all():
        raise ValueError('Invalid recorded latency.')
    latency_summary=latency.groupby('method').latency_ms.agg(n_queries='count',mean_ms='mean',median_ms='median',p95_ms=lambda s:s.quantile(.95)).reset_index()
    sizes=[]
    for method,index,manifest in [('tfidf','tfidf_index.joblib','tfidf_index_manifest.json'),('semantic_faiss','semantic_faiss.index','semantic_faiss_manifest.json')]:
        folder=root/'artifacts/indexes'
        p=folder/index
        m=read_json(folder/manifest)
        h=hashlib.sha256(p.read_bytes()).hexdigest()
        if h!=m['index_sha256'] or p.stat().st_size!=m['index_size_bytes']:
            raise ValueError(f'{method} index integrity mismatch.')
        sizes.append(dict(method=method,index_bytes=p.stat().st_size,index_mib=p.stat().st_size/1024**2,index_sha256=h))
    latency_summary=latency_summary.merge(pd.DataFrame(sizes),on='method',validate='one_to_one')
    unanswerable=per_query.loc[~per_query.has_answer,['method','question_id','k','returned_chunks','top_score','no_answer_context_returned']].copy()
    no_answer_summary=unanswerable.groupby(['method','k']).agg(n_questions=('question_id','count'),context_return_rate=('no_answer_context_returned','mean'),mean_returned_chunks=('returned_chunks','mean'),mean_top_score=('top_score','mean')).reset_index()
    outputs={'comparison_paired_metrics.csv':paired,'comparison_metric_summary.csv':summary,
             'comparison_failure_details.csv':failures,'comparison_failure_counts.csv':counts,
             'comparison_union_diagnostics.csv':union,'comparison_query_latency.csv':latency,
             'comparison_efficiency_summary.csv':latency_summary,'comparison_unanswerable_summary.csv':no_answer_summary}
    for filename,df in outputs.items(): df.to_csv(metrics/filename,index=False)
    info={'split':'dev','questions':12,'methods':list(METHODS),'k_values':[1,3,5,10],
          'paired_metric_rows':len(paired),'failure_rows':len(failures),'union_rows':len(union),
          'step10_manifest_sha256':hashlib.sha256((metrics/'retrieval_metrics_manifest.json').read_bytes()).hexdigest(),
          'output_hashes':{f:hashlib.sha256((metrics/f).read_bytes()).hexdigest() for f in outputs},
          'union_policy':'Unranked deduplicated union of both Top-K lists; up to 2K chunks; diagnostic only.',
          'latency_policy':'Saved notebook timings; not a controlled repeated benchmark.',
          'index_size_policy':'Current persisted index files only; excludes model weights, external metadata and embedding artifacts. Prior rankings lack index hashes.',
          'final_test_loaded':False,'parameters_selected':False}
    (metrics/'retrieval_comparison_manifest.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
    print('RETRIEVAL COMPARISON SUCCESSFUL')
    print(f'Paired metric rows: {len(paired)} | Failure rows: {len(failures)} | Union rows: {len(union)}')
    print('Development questions: 12 | Final test questions loaded: 0')
    print('No parameters selected. Proceed to Step 12 after reviewing results.')
    return outputs

if __name__=='__main__': run()
