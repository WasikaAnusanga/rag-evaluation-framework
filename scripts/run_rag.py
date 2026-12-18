"""Step 15: safe preview, single live demo, or resumable development-only RAG run."""
from __future__ import annotations
import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path
from collections import Counter
from dataclasses import asdict
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.generation.rag_pipeline import RAGPipeline
from src.generation.rag_prompt import PROMPT_VERSION
from src.generation.gemini_client import GeminiSettings
from src.retrieval.retrieval_optimizer import sha256, read_json, read_jsonl, CONFIG_PATH, CATEGORIES
from src.evaluation.retrieval_metrics import evaluate_query


def atomic_text(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix+'.tmp')
    temp.write_text(text, encoding='utf-8')
    os.replace(temp, path)


def write_json(path, data):
    atomic_text(path, json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


def load_development(root):
    path = root/'data/evaluation/development_questions.jsonl'
    manifest = read_json(path.parent/'evaluation_manifest.json')
    corpus = root/'data/processed/document_chunks.jsonl'
    if (manifest['status'] != 'reviewed' or manifest['output_hashes'][path.name] != sha256(path)
        or manifest['fingerprints'][corpus.name] != sha256(corpus)):
        raise ValueError('Development labels or corpus checksum mismatch.')
    questions = read_jsonl(path)
    if (len(questions)!=12 or len({q['question_id'] for q in questions})!=12
        or Counter(q['category'] for q in questions)!={c:3 for c in CATEGORIES}
        or any(q['split']!='dev' or q['label_status']!='reviewed' for q in questions)):
        raise ValueError('Only 12 balanced reviewed development questions are allowed.')
    return questions


def fingerprint(root, live, dev):
    paths = [CONFIG_PATH, 'config/settings.yaml', 'src/generation/gemini_client.py',
             'src/generation/rag_prompt.py', 'src/generation/rag_pipeline.py',
             'src/retrieval/retrieval_optimizer.py', 'src/retrieval/tfidf_retriever.py',
             'src/retrieval/faiss_retriever.py', 'src/retrieval/semantic_embedder.py',
             'src/evaluation/retrieval_metrics.py', 'scripts/run_rag.py']
    if dev: paths.append('data/evaluation/development_questions.jsonl')
    settings = asdict(GeminiSettings.from_project(root)) if live else None
    return dict(format_version=1, mode='live' if live else 'preview', prompt_version=PROMPT_VERSION,
                generation_settings=settings, input_hashes={p:sha256(root/p) for p in paths},
                evaluation_split='dev' if dev else 'none', final_test_loaded=False)


def summary_row(record):
    response = record.get('response') or {}
    generation = record.get('generation') or {}
    usage = generation.get('usage') or {}
    retrieval = record.get('retrieval_metrics') or {}
    return dict(question_id=record['question_id'],category=record.get('category'),
                outcome=record['outcome'],transport_status=record['transport_status'],
                contract_pass=record['contract_pass'],response_status=response.get('status'),
                source_count=record['source_count'],context_words=record['context_words'],
                evidence_coverage_at_k=retrieval.get('evidence_coverage_at_k'),
                complete_evidence_at_k=retrieval.get('complete_evidence_at_k'),
                retrieval_ms=record['retrieval_ms'],generation_ms=generation.get('latency_ms'),
                total_latency_ms=record['total_latency_ms'],attempts=generation.get('attempts'),
                prompt_tokens=usage.get('prompt_token_count'),candidate_tokens=usage.get('candidates_token_count'),
                thought_tokens=usage.get('thoughts_token_count'),total_tokens=usage.get('total_token_count'))


def save_checkpoint(directory, base, records, planned):
    import io
    out=directory/'responses.jsonl'; summary=directory/'summary.csv'
    atomic_text(out, ''.join(json.dumps(r,ensure_ascii=False,allow_nan=False)+'\n' for r in records))
    rows=[summary_row(r) for r in records]
    if rows:
        buffer=io.StringIO(newline=''); writer=csv.DictWriter(buffer,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
        atomic_text(summary, buffer.getvalue())
    manifest=dict(base, planned_questions=planned, recorded_questions=len(records),
        completed=len(records)==planned, outcome_counts=dict(Counter(r['outcome'] for r in records)),
        responses_sha256=sha256(out), summary_sha256=sha256(summary) if rows else None)
    write_json(directory/'manifest.json',manifest)
    return manifest


def run_development(root, pipeline, directory, base, *, resume=False):
    questions=load_development(root)
    qids=[q['question_id'] for q in questions]
    path=directory/'manifest.json'; records=[]
    if directory.exists():
        if not resume: raise ValueError('Run directory already exists. Use --resume or a new --run-id.')
        previous=read_json(path)
        if any(previous.get(k)!=v for k,v in base.items()):
            raise ValueError('Run configuration changed; cannot resume.')
        if previous['responses_sha256']!=sha256(directory/'responses.jsonl'):
            raise ValueError('Saved responses checksum mismatch.')
        records=read_jsonl(directory/'responses.jsonl')
        if ([r['question_id'] for r in records]!=qids[:len(records)] or
            previous['recorded_questions']!=len(records) or previous['planned_questions']!=len(qids) or
            any(r['question']!=q['question'] for r,q in zip(records,questions))):
            raise ValueError('Checkpoint question order mismatch.')
    else:
        if resume: raise ValueError('No existing run to resume.')
        directory.mkdir(parents=True)
        save_checkpoint(directory,base,records,len(qids))
    for q in questions[len(records):]:
        # Send only question text to the pipeline. Attach labels/metrics after generation.
        r=pipeline.answer(q['question'],label='rag_dev_'+q['question_id'])
        r.update(question_id=q['question_id'],split='dev',category=q['category'],
                 retrieval_metrics=evaluate_query(q,r['retrieved_chunks'],pipeline.config['top_k']))
        records.append(r)
        save_checkpoint(directory,base,records,len(qids))
        print(f"{q['question_id']}: {r['outcome']} | sources={r['source_count']}",flush=True)
        # Preserve unsuccessful records; resume continues to the next question.
        if r['outcome']=='api_error':
            print('API error recorded; stopped to protect quota. Resume after resolving the issue.')
            break
    manifest=save_checkpoint(directory,base,records,len(qids))
    print(f"Development records: {len(records)}/12 | outcomes: {manifest['outcome_counts']}")
    print('Final test questions loaded: 0')
    return 0 if manifest['completed'] and all(r['outcome'] in ('success','preview') for r in records) else 1


def main():
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument('--question');mode.add_argument('--development',action='store_true')
    p.add_argument('--live',action='store_true',help='Authorize live API calls; otherwise preview only.')
    p.add_argument('--run-id',default=None);p.add_argument('--resume',action='store_true')
    args=p.parse_args()
    if args.question is not None and args.resume: p.error('--resume only supports development runs.')
    run_id=args.run_id or ('dev-live' if args.live else 'dev-preview') if args.development else (args.run_id or ('demo-live' if args.live else 'demo-preview'))
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',run_id): p.error('Invalid run ID.')
    directory=ROOT/'outputs/rag_runs'/run_id
    base=fingerprint(ROOT,args.live,args.development)
    if PROMPT_VERSION!='rag-grounded-v2': raise ValueError('Install the revised Step 14 prompt module first.')
    if directory.exists() and not args.resume: raise ValueError('Run already exists; choose a new --run-id or resume development.')
    pipeline=RAGPipeline.load(ROOT,live=args.live)
    try:
        if args.development: return run_development(ROOT,pipeline,directory,base,resume=args.resume)
        record=pipeline.answer(args.question,label='rag_demo')
        record.update(question_id='demo',split='none',category=None)
        directory.mkdir(parents=True,exist_ok=False)
        save_checkpoint(directory,base,[record],1)
        print(f"Method: {pipeline.config['method']} | Top-K: {pipeline.config['top_k']}")
        print(f"Outcome: {record['outcome']} | Sources: {record['source_count']}")
        if record['validated_answer'] is not None:
            print(record['validated_answer'])
            for citation in record['resolved_citations']:
                print(citation['source_id'],citation['chunk_id'],citation.get('citation_urls') or citation.get('source_url'))
        elif record['outcome']=='preview':
            for s in record['sources']: print(s['source_id'],s['chunk_id'],s['python_version'],s['section_title'])
            print('Preview only; no Gemini request made.')
        else: print('No validated answer. Inspect saved outcome and diagnostic fields.')
        print('Saved:',directory)
        return 0 if record['outcome'] in ('success','preview') else 1
    finally: pipeline.close()

if __name__=='__main__': sys.exit(main())
