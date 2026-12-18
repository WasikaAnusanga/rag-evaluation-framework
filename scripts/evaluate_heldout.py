"""Held-out category evaluation, using the frozen Step 15 pipeline and Step 16 rubric."""
from __future__ import annotations
import argparse, json, sys, re
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import evaluate_generation as ev
from scripts.run_rag import fingerprint, save_checkpoint, atomic_text
from src.evaluation.generation_metrics import EXPECTED_STATUS, REVIEW_FIELDS, OUTCOMES, evaluate_generation, summarize
from src.evaluation.retrieval_metrics import evaluate_query

CATEGORIES=tuple(EXPECTED_STATUS)
LABELS='data/evaluation/questions.jsonl'
CORPUS='data/processed/document_chunks.jsonl'
FREEZE='config/heldout_protocol.json'
RUN_IDS=dict(fully_answerable='test-fully-answerable',partially_answerable='test-partially-answerable',unanswerable='test-unanswerable',conflicting='test-conflicting')


def protocol(root):
    """Require an intact reviewed development experiment; freeze before reading test labels."""
    dev=root/'outputs/rag_runs/dev-live/manifest.json'
    rm=ev.read_json(dev)
    review=root/'outputs/generation_evaluation/dev-live'
    gm=ev.read_json(review/'generation_metrics_manifest.json')
    if (gm['split']!='dev' or gm['questions']!=12 or gm['final_test_loaded'] is not False or gm['run_id']!='dev-live'):
        raise ValueError('Complete Step 16 first.')
    for name,digest in gm['output_hashes'].items():
        if ev.sha(review/name)!=digest: raise ValueError('Development review output changed: '+name)
    for name,digest in gm['input_hashes'].items():
        if ev.sha(root/name)!=digest: raise ValueError('Development evaluation input changed: '+name)
    current=fingerprint(root,True,True)
    if (not rm['completed'] or rm['recorded_questions']!=12 or rm['evaluation_split']!='dev'
        or rm['final_test_loaded'] is not False or rm['mode']!='live' or rm['prompt_version']!='rag-grounded-v2'
        or any(rm.get(k)!=current[k] for k in ('prompt_version','generation_settings','input_hashes'))):
        raise ValueError('Current pipeline differs from the completed development run. Do not tune on held-out data.')
    em=ev.read_json(root/'data/evaluation/evaluation_manifest.json')
    if em['status']!='reviewed' or em['test_questions']!=60 or em['fingerprints']['document_chunks.jsonl']!=ev.sha(root/CORPUS):
        raise ValueError('Reviewed dataset/corpus mismatch.')
    extra=['src/evaluation/generation_metrics.py','scripts/evaluate_generation.py','scripts/evaluate_heldout.py','data/evaluation/evaluation_manifest.json']
    result=dict(version=1,source_development_run='dev-live',development_run_sha256=ev.sha(dev),
        development_metrics_sha256=ev.sha(review/'generation_metrics_manifest.json'),
        generation_settings=current['generation_settings'],prompt_version=current['prompt_version'],
        input_hashes={**current['input_hashes'],**{p:ev.sha(root/p) for p in extra}},
        test_labels_sha256=em['output_hashes']['questions.jsonl'],corpus_sha256=ev.sha(root/CORPUS),
        categories=list(CATEGORIES),questions_per_category=15,
        scoring='Step 16 rubric and metrics unchanged; no tuning after test access; preserve failed requests')
    path=root/FREEZE
    if path.exists():
        if ev.read_json(path)!=result: raise ValueError('Held-out protocol changed. Preserve original experiment; do not overwrite freeze.')
    else:
        if any((root/'outputs/rag_runs'/r).exists() for r in RUN_IDS.values()):
            raise ValueError('Held-out records exist without the protocol freeze.')
        atomic_text(path,json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    return result


def load_category(root, category, frozen):
    if category not in CATEGORIES: raise ValueError('Unknown category.')
    path=root/LABELS
    if ev.sha(path)!=frozen['test_labels_sha256']: raise ValueError('Test label checksum mismatch.')
    qs=ev.read_jsonl(path)
    if (len(qs)!=60 or len({q['question_id'] for q in qs})!=60 or Counter(q['category'] for q in qs)!={c:15 for c in CATEGORIES}
        or any(q['split']!='test' or q['label_status']!='reviewed' for q in qs)):
        raise ValueError('Expected 60 unique reviewed test questions, 15 per category.')
    return [q for q in qs if q['category']==category]


def base_manifest(root,category,frozen):
    return dict(format_version=1,mode='live',evaluation_split='test',final_test_loaded=True,
        category=category,prompt_version=frozen['prompt_version'],generation_settings=frozen['generation_settings'],
        protocol_sha256=ev.sha(root/FREEZE),input_hashes={**frozen['input_hashes'],LABELS:frozen['test_labels_sha256']},
        test_dataset_records_loaded=60,selected_category_questions=15)


def checkpoint_records(directory,base,qs):
    m=ev.read_json(directory/'manifest.json')
    if any(m.get(k)!=v for k,v in base.items()): raise ValueError('Checkpoint protocol mismatch.')
    if ev.sha(directory/'responses.jsonl')!=m['responses_sha256']: raise ValueError('Checkpoint responses changed.')
    records=ev.read_jsonl(directory/'responses.jsonl')
    if (len(records)!=m['recorded_questions'] or m['planned_questions']!=len(qs) or len(records)>len(qs)
        or m['completed']!=(len(records)==len(qs)) or Counter(r['outcome'] for r in records)!=m['outcome_counts']
        or any(r['question_id']!=q['question_id'] or r['question']!=q['question'] or r['category']!=q['category'] or r['split']!='test' for q,r in zip(qs,records))):
        raise ValueError('Checkpoint record mismatch.')
    if records and ev.sha(directory/'summary.csv')!=m['summary_sha256']: raise ValueError('Checkpoint summary changed.')
    return records,m


def run_category(root,category,pipeline,qs,base,*,resume=False):
    dest=root/'outputs/rag_runs'/RUN_IDS[category]
    if dest.exists():
        if not resume: raise ValueError('Run exists; use --resume. Do not overwrite held-out predictions.')
        records,_=checkpoint_records(dest,base,qs)
    else:
        if resume: raise ValueError('No checkpoint to resume.')
        dest.mkdir(parents=True);records=[];save_checkpoint(dest,base,records,len(qs))
    for q in qs[len(records):]:
        r=pipeline.answer(q['question'],label='rag_test_'+q['question_id'])
        if r['outcome'] not in OUTCOMES: raise ValueError('Held-out evaluation requires live predictions.')
        r.update(question_id=q['question_id'],split='test',category=category,
                 retrieval_metrics=evaluate_query(q,r['retrieved_chunks'],pipeline.config['top_k']))
        records.append(r);save_checkpoint(dest,base,records,len(qs))
        print(f"{q['question_id']}: {r['outcome']} | sources={r['source_count']}",flush=True)
        if r['outcome']=='api_error':
            print('API failure preserved. Resolve issue, then resume at next unrecorded question.');break
    print(f'{category}: {len(records)}/{len(qs)} recorded | {dict(Counter(r["outcome"] for r in records))}')
    return len(records)==len(qs)


def load_review_inputs(root,category,qs,base):
    run=root/'outputs/rag_runs'/RUN_IDS[category]
    records,m=checkpoint_records(run,base,qs)
    if not m['completed']: raise ValueError('Complete all 15 records before review.')
    raw=ev.read_jsonl(root/CORPUS);chunks={c['chunk_id']:c for c in raw}
    if len(raw)!=len(chunks): raise ValueError('Duplicate corpus chunk IDs.')
    config=ev.read_json(root/'config/retrieval_config.json')['selected_configuration']
    from src.generation.rag_prompt import build_prompt
    for q,r in zip(qs,records):
        hits=r['retrieved_chunks'];sources=r['sources']
        if (r['context_mode']!='retrieved' or r['prompt_version']!=base['prompt_version'] or r['outcome'] not in OUTCOMES
            or r['retrieval_config']!=config or len(hits)>config['top_k'] or r['source_count']!=len(hits)
            or r['retrieved_chunk_ids']!=[h['chunk_id'] for h in hits]): raise ValueError('Invalid retrieval trace.')
        for h in hits:
            if any(h.get(k)!=v for k,v in chunks[h['chunk_id']].items()): raise ValueError('Source differs from corpus.')
        bundle=build_prompt(q['question'],hits)
        if (r['prompt']!=bundle.prompt or r['system_instruction']!=bundle.system_instruction or r['prompt_sha256']!=bundle.prompt_sha256
            or sources!=list(bundle.sources) or r['retrieval_metrics']!=evaluate_query(q,hits,config['top_k'])):
            raise ValueError('Prompt, source mapping or retrieval metric mismatch.')
    paths=[root/LABELS,root/CORPUS,root/FREEZE,run/'manifest.json',run/'responses.jsonl',run/'summary.csv']
    fp={p.relative_to(root).as_posix():ev.sha(p) for p in paths}
    return records,fp


def prepare(root,category,qs,base):
    records,fp=load_review_inputs(root,category,qs,base)
    dest=root/'outputs/generation_evaluation'/RUN_IDS[category];dest.mkdir(parents=True,exist_ok=True)
    if (dest/'generation_review.csv').exists(): raise ValueError('Review already exists; do not overwrite.')
    ev.write_csv(dest/'generation_review.csv',ev.review_rows(qs,records))
    (dest/'review_packet.md').write_text(ev.packet(qs,records).replace('# Step 16 — generation review packet','# Held-out generation review packet',1),encoding='utf-8')
    ev.write_json(dest/'review_manifest.json',dict(split='test',category=category,run_id=RUN_IDS[category],questions=len(qs),final_test_loaded=True,input_hashes=fp,review_packet_sha256=ev.sha(dest/'review_packet.md')))
    print('REVIEW PREPARED:',dest);return dest


def finalize(root,category,qs,base):
    records,fp=load_review_inputs(root,category,qs,base)
    dest=root/'outputs/generation_evaluation'/RUN_IDS[category];m=ev.read_json(dest/'review_manifest.json')
    if m['input_hashes']!=fp or m['category']!=category or m['run_id']!=RUN_IDS[category] or ev.sha(dest/'review_packet.md')!=m['review_packet_sha256']:
        raise ValueError('Review input changed.')
    reviews=ev.read_csv(dest/'generation_review.csv');byid={r['question_id']:r for r in reviews}
    if len(reviews)!=len(qs) or len(byid)!=len(qs) or set(byid)!={q['question_id'] for q in qs}: raise ValueError('Review must include all 15 unique questions.')
    rows=[];audits=[];errors=[]
    for q,r,exp in zip(qs,records,ev.review_rows(qs,records)):
        try:
            rev=byid[q['question_id']]
            if any(rev.get(k)!=str(v) for k,v in exp.items() if k not in REVIEW_FIELDS): raise ValueError('Read-only metadata changed.')
            row,audit=evaluate_generation(q,r,rev); rows.append(row);audits.append(audit)
        except (ValueError,KeyError,TypeError) as e: errors.append(q['question_id']+': '+str(e))
    if errors: raise ValueError('Review incomplete or invalid:\n'+'\n'.join(errors))
    summary=[dict(category=category,**summarize(rows))]
    confusion=[dict(expected_status=EXPECTED_STATUS[category],actual_status=s,count=sum((r['response_status'] or 'no_response')==s for r in rows)) for s in (*EXPECTED_STATUS.values(),'no_response')]
    retrieval=[dict(question_id=q['question_id'],**{k:v for k,v in r['retrieval_metrics'].items() if k!='question_id'}) for q,r in zip(qs,records)]
    for name,data in [('generation_per_question.csv',rows),('generation_summary.csv',summary),('generation_status_confusion.csv',confusion),('retrieval_per_question.csv',retrieval)]: ev.write_csv(dest/name,data)
    atomic_text(dest/'generation_claim_audit.jsonl',''.join(json.dumps(x,ensure_ascii=False,allow_nan=False)+'\n' for x in audits))
    files=['generation_per_question.csv','generation_summary.csv','generation_status_confusion.csv','retrieval_per_question.csv','generation_claim_audit.jsonl','generation_review.csv']
    ev.write_json(dest/'generation_metrics_manifest.json',dict(split='test',category=category,run_id=RUN_IDS[category],questions=len(qs),final_test_loaded=True,input_hashes=fp,output_hashes={f:ev.sha(dest/f) for f in files},scoring='Unchanged Step 16 rubric; AI-assisted or human annotations require reviewer verification'))
    print(f'HELD-OUT EVALUATION FINALIZED — {len(rows)} questions; no additional API calls.');return rows,summary


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--category',choices=CATEGORIES,default='fully_answerable')
    g=p.add_mutually_exclusive_group(required=True);g.add_argument('--live',action='store_true');g.add_argument('--prepare',action='store_true');g.add_argument('--finalize',action='store_true');p.add_argument('--resume',action='store_true');a=p.parse_args()
    if a.resume and not a.live: p.error('--resume requires --live')
    frozen=protocol(ROOT);qs=load_category(ROOT,a.category,frozen);base=base_manifest(ROOT,a.category,frozen)
    if a.prepare: prepare(ROOT,a.category,qs,base)
    elif a.finalize: finalize(ROOT,a.category,qs,base)
    else:
        from src.generation.rag_pipeline import RAGPipeline
        pipeline=RAGPipeline.load(ROOT,live=True)
        try: return 0 if run_category(ROOT,a.category,pipeline,qs,base,resume=a.resume) else 1
        finally: pipeline.close()
    return 0

if __name__=='__main__': sys.exit(main())
