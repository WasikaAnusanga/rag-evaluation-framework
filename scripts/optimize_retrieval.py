"""Step 12: run the fixed parameter grid on development questions and freeze selection."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pandas as pd
from src.retrieval.retrieval_optimizer import (artifact_hashes,read_json,read_jsonl,sha256,load_retrievers,
    optimise,apply_configuration,CONFIG_PATH,DEPTH,KS,CATEGORIES,ARTIFACTS)
from src.evaluation.retrieval_metrics import evaluate_query, METRIC_COLUMNS
from scripts.evaluate_retrieval import validate_rankings


def write_json(path, value):
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+'\n',encoding='utf-8')


def write_jsonl(path, rows):
    with path.open('w',encoding='utf-8') as f:
        for r in rows:
            f.write(json.dumps(r,ensure_ascii=False,allow_nan=False)+'\n')


def run(root=ROOT):
    root=Path(root)
    dev=root/'data/evaluation/development_questions.jsonl'
    eval_manifest=read_json(dev.parent/'evaluation_manifest.json')
    source=root/ARTIFACTS[0]
    source_hash=sha256(source)
    dev_hash=sha256(dev)
    if (eval_manifest['status']!='reviewed' or eval_manifest['output_hashes'][dev.name]!=dev_hash or
        eval_manifest['fingerprints'][source.name]!=source_hash):
        raise ValueError('Development labels or corpus checksum mismatch.')
    questions=read_jsonl(dev)
    from collections import Counter
    if (len(questions)!=12 or len({q['question_id'] for q in questions})!=12 or
        Counter(q['category'] for q in questions)!={c:3 for c in CATEGORIES} or
        any(q['split']!='dev' or q['label_status']!='reviewed' for q in questions)):
        raise ValueError('Expected 12 reviewed development questions.')
    hashes=artifact_hashes(root)
    retrievers,chunks=load_retrievers(root)
    cmap={c['chunk_id']:c for c in chunks}
    docids={c['document_id'] for c in chunks}
    for q in questions:
        if (q['has_answer']!=(q['category']!='unanswerable') or not set(q['relevant_chunk_ids'])<=set(cmap)
                or not set(q['relevant_document_ids'])<=docids):
            raise ValueError('Question labels do not match corpus.')
        full=evaluate_query(q,chunks,len(chunks))
        if q['has_answer'] and full['complete_evidence_at_k']!=1:
            raise ValueError('Ground truth evidence not covered by corpus.')
    records={}
    rankings={}
    for method,retriever in retrievers.items():
        print(f'Regenerating {method} development rankings...',flush=True)
        rec=[]
        for q in questions:
            hits=retriever.search(q['question'],top_k=DEPTH)
            rec.append(dict(question_id=q['question_id'],question=q['question'],category=q['category'],
                            method=method,requested_k=DEPTH,results=hits))
        checked=validate_rankings(rec,questions,cmap,method)
        records[method]=rec
        rankings[method]={qid:r['results'] for qid,r in checked.items()}
    if hashes!=artifact_hashes(root) or dev_hash!=sha256(dev):
        raise ValueError('Input files changed during optimisation.')
    detail,summary,selected,best=optimise(questions,rankings,chunks)
    order={c['chunk_id']:i for i,c in enumerate(chunks)}
    selected_records=[]
    for q in questions:
        qid=q['question_id']
        hits=apply_configuration(selected,rankings['tfidf'][qid],rankings['semantic_faiss'][qid],order)
        selected_records.append(dict(question_id=qid,question=q['question'],category=q['category'],split='dev',
            method=selected['method'],config_id=selected['config_id'],requested_k=selected['top_k'],results=hits))
    # Freeze a deterministic configuration, never choose parameters using final-test labels.
    frozen=dict(format_version=1,selection_split='dev',final_test_loaded=False,
                selected_configuration=selected,development_labels_sha256=dev_hash,
                artifact_hashes=hashes, selection_rule=['max evidence coverage','max complete evidence rate',
                    'max precision','min unanswerable context return rate','min top_k','min mean context words',
                    'prefer single retriever','lexicographic config_id'],
                development_metrics={m:best[m] for m in (*METRIC_COLUMNS,'no_answer_context_return_rate','mean_context_words','mean_returned_chunks')})
    config_path=root/CONFIG_PATH
    if config_path.exists() and read_json(config_path)!=frozen:
        raise ValueError('A different frozen configuration already exists. Preserve it and investigate; do not silently overwrite.')
    metrics=root/'outputs/metrics'; predictions=root/'outputs/predictions'
    for p in (metrics,predictions,config_path.parent): p.mkdir(parents=True,exist_ok=True)
    files={}
    for name,rows in [('retrieval_optimization_per_question.csv',detail),('retrieval_optimization_summary.csv',summary)]:
        path=metrics/name; pd.DataFrame(rows).to_csv(path,index=False); files[name]=path
    for method,rec in records.items():
        name=f'optimization_{method}_development_rankings.jsonl'
        path=predictions/name; write_jsonl(path,rec); files[name]=path
    name='optimized_development_rankings.jsonl'
    path=predictions/name; write_jsonl(path,selected_records); files[name]=path
    write_json(config_path,frozen)
    write_json(metrics/'retrieval_optimization_manifest.json',dict(split='dev',final_test_loaded=False,
        configurations=48,per_question_rows=len(detail),summary_rows=len(summary),selected_config_id=selected['config_id'],
        frozen_config_sha256=sha256(config_path),artifact_hashes=hashes,development_labels_sha256=dev_hash,
        output_hashes={str(p.relative_to(root).as_posix()):sha256(p) for p in files.values()}))
    print('RETRIEVAL OPTIMIZATION SUCCESSFUL')
    print(f'Configurations: 48 | Per-question rows: {len(detail)} | Summary rows: {len(summary)}')
    print(f'Selected: {selected["config_id"]}')
    print(f'Evidence coverage: {best["evidence_coverage_at_k"]:.4f} | Complete evidence: {best["complete_evidence_at_k"]:.4f}')
    print('Frozen: config/retrieval_config.json | Final test questions loaded: 0')
    return frozen


if __name__=='__main__':
    run()
