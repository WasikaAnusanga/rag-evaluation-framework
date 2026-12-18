"""Step 21: paired oracle-context diagnostic; never overwrite original held-out runs."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from collections import Counter, defaultdict
from types import SimpleNamespace
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import evaluate_heldout as h, evaluate_generation as ev
from scripts.run_rag import save_checkpoint, atomic_text
from src.evaluation.retrieval_metrics import evidence_group_coverage
from src.evaluation.generation_metrics import evaluate_generation, summarize, REVIEW_FIELDS, OUTCOMES, EXPECTED_STATUS
from src.generation.rag_prompt import build_prompt

POLICY = 'canonical full chunks; greedy span cover per alternative; choose fewest chunks then words then IDs; union across groups; sorted chunk IDs; no retrieval budget; empty unanswerable control'

def select_context(q, chunks):
    """Select source chunks, not annotated answer text. Deterministic greedy cover, not guaranteed globally minimal."""
    groups = q['evidence_groups']
    if q['category']=='unanswerable':
        if groups or q['has_answer']: raise ValueError('Invalid unanswerable label.')
        return []
    if not groups or not q['has_answer']: raise ValueError('Missing answerable evidence groups.')
    chosen = set()
    for group in groups:
        options=[]
        for alt in group['alternatives']:
            start,end=alt['word_start'],alt['word_end']
            if type(start) is not int or type(end) is not int or not 0<=start<end: raise ValueError('Invalid evidence span.')
            remaining=set(range(start,end)); overlaps=defaultdict(set)
            for cid in alt['supporting_chunk_ids']:
                c=chunks[cid]
                if c['document_id']!=alt['document_id'] or c['python_version']!=alt['python_version']:
                    raise ValueError('Evidence version/document mismatch.')
                for s in c['block_spans']:
                    if s['block_id']==alt['block_id']:
                        overlaps[cid].update(range(max(start,s['word_start']),min(end,s['word_end'])))
            picks=[]
            while remaining:
                candidates=[cid for cid,words in overlaps.items() if words & remaining]
                if not candidates: break
                cid=min(candidates,key=lambda c:(-len(overlaps[c]&remaining),len(chunks[c]['text'].split()),c))
                picks.append(cid);remaining-=overlaps[cid]
            if not remaining:
                ids=tuple(sorted(picks));options.append((len(ids),sum(len(chunks[c]['text'].split()) for c in ids),ids))
        if not options: raise ValueError(f"{q['question_id']}: no complete canonical evidence for {group['group_id']}")
        chosen.update(min(options)[2])
    hits=[dict(chunks[cid],rank=i) for i,cid in enumerate(sorted(chosen),1)]
    if not all(evidence_group_coverage(groups,hits).values()): raise ValueError('Oracle evidence incomplete.')
    return hits

def coverage(q,hits):
    covered=evidence_group_coverage(q['evidence_groups'],hits)
    return dict(evidence_coverage_at_k=sum(covered.values())/len(covered) if covered else None,
                complete_evidence_at_k=float(all(covered.values())) if covered else None)

def validate_reviews(qs,records,reviews):
    byid={r['question_id']:r for r in reviews}
    if len(reviews)!=len(qs) or len(byid)!=len(qs) or set(byid)!={q['question_id'] for q in qs}: raise ValueError('Review IDs mismatch.')
    rows=[];audits=[]
    for q,r,exp in zip(qs,records,ev.review_rows(qs,records)):
        rev=byid[q['question_id']]
        if any(rev.get(k)!=str(v) for k,v in exp.items() if k not in REVIEW_FIELDS): raise ValueError(q['question_id']+': review metadata changed.')
        try: row,audit=evaluate_generation(q,r,rev)
        except (ValueError,KeyError,TypeError) as e: raise ValueError(q['question_id']+': '+str(e)) from e
        rows.append(row);audits.append(audit)
    return rows,audits

def inputs(root):
    if not (root/h.FREEZE).is_file(): raise ValueError('Complete Steps 17–20 first.')
    frozen=h.protocol(root); config=ev.read_json(root/'config/retrieval_config.json')['selected_configuration']
    raw=ev.read_jsonl(root/h.CORPUS);chunks={c['chunk_id']:c for c in raw}
    if len(raw)!=len(chunks): raise ValueError('Duplicate corpus chunks.')
    fp={h.FREEZE:ev.sha(root/h.FREEZE),h.CORPUS:ev.sha(root/h.CORPUS),h.LABELS:ev.sha(root/h.LABELS),
        'scripts/evaluate_oracle.py':ev.sha(root/'scripts/evaluate_oracle.py')}
    allq={};baseline={};plans={}
    for cat in h.CATEGORIES:
        qs=h.load_category(root,cat,frozen);base=h.base_manifest(root,cat,frozen)
        records,runfp=h.load_review_inputs(root,cat,qs,base);fp.update(runfp)
        dest=root/'outputs/generation_evaluation'/h.RUN_IDS[cat];m=ev.read_json(dest/'generation_metrics_manifest.json')
        if m['input_hashes']!=runfp or m['category']!=cat or m['run_id']!=h.RUN_IDS[cat] or m['questions']!=15 or m['split']!='test': raise ValueError('Baseline review manifest mismatch.')
        required={'generation_review.csv','generation_per_question.csv','generation_summary.csv','generation_status_confusion.csv','retrieval_per_question.csv','generation_claim_audit.jsonl'}
        if not required<=set(m['output_hashes']): raise ValueError('Baseline output hashes incomplete.')
        for name,digest in m['output_hashes'].items():
            path=dest/name
            if ev.sha(path)!=digest: raise ValueError('Baseline artifact changed: '+str(path))
            fp[path.relative_to(root).as_posix()]=digest
        fp[(dest/'generation_metrics_manifest.json').relative_to(root).as_posix()]=ev.sha(dest/'generation_metrics_manifest.json')
        rows,_=validate_reviews(qs,records,ev.read_csv(dest/'generation_review.csv'))
        saved=ev.read_csv(dest/'generation_per_question.csv')
        if saved!=[{k:'' if v is None else str(v) for k,v in r.items()} for r in rows]: raise ValueError('Baseline saved metrics disagree with reviewed scores.')
        allq[cat]=qs
        for q,r,row in zip(qs,records,rows):
            baseline[q['question_id']]=(r,row)
            plans[q['question_id']]=select_context(q,chunks)
    protocol=dict(version=1,policy=POLICY,scope='all 60 held-out questions; 45 evidence-backed and 15 empty controls',input_hashes=fp,
                  generation_settings=frozen['generation_settings'],prompt_version=frozen['prompt_version'],
                  plan={qid:[c['chunk_id'] for c in hits] for qid,hits in plans.items()})
    return allq,baseline,plans,config,protocol

def freeze(root,protocol):
    path=root/'config/oracle_protocol.json'
    if path.exists():
        if ev.read_json(path)!=protocol: raise ValueError('Oracle protocol or baseline changed. Do not overwrite.')
    else:
        if any(run_dir(root,c).exists() for c in h.CATEGORIES): raise ValueError('Oracle runs exist without protocol.')
        atomic_text(path,json.dumps(protocol,indent=2,ensure_ascii=False)+'\n')
    return ev.sha(path)

def run_dir(root,cat): return root/'outputs/rag_runs'/('oracle-'+cat.replace('_','-'))
def review_dir(root,cat): return root/'outputs/generation_evaluation'/run_dir(root,cat).name

def manifest_base(root,cat,protocol):
    return dict(format_version=1,mode='live',evaluation_split='test',final_test_loaded=True,category=cat,context_mode='oracle',
        prompt_version=protocol['prompt_version'],generation_settings=protocol['generation_settings'],oracle_protocol_sha256=ev.sha(root/'config/oracle_protocol.json'),
        planned_context_policy=POLICY)

def run(root,cat,qs,plans,base,pipeline,resume=False):
    dest=run_dir(root,cat)
    if dest.exists():
        if not resume: raise ValueError('Oracle run exists; use --resume to preserve records.')
        records,_=h.checkpoint_records(dest,base,qs)
        validate_records(qs,records,plans,base,pipeline.config)
    else:
        if resume: raise ValueError('No checkpoint exists to resume.')
        dest.mkdir(parents=True);records=[];save_checkpoint(dest,base,records,len(qs))
    for q in qs[len(records):]:
        hits=plans[q['question_id']]
        r=pipeline.answer_with_context(q['question'],hits,label='rag_oracle_'+q['question_id'],context_mode='oracle')
        if r['outcome'] not in OUTCOMES: raise ValueError('Live responses required.')
        r.update(question_id=q['question_id'],split='test',category=cat,retrieval_metrics=coverage(q,hits))
        records.append(r);save_checkpoint(dest,base,records,len(qs))
        print(f"{q['question_id']}: {r['outcome']} | oracle chunks={len(hits)}",flush=True)
        if r['outcome']=='api_error':
            print('API failure preserved; resolve issue and resume.');break
    return len(records)==len(qs)

def validate_records(qs,records,plans,base,config):
    for q,r in zip(qs,records):
        hits=plans[q['question_id']];bundle=build_prompt(q['question'],hits)
        if (r['retrieved_chunks']!=hits or r['retrieved_chunk_ids']!=[x['chunk_id'] for x in hits] or r['source_count']!=len(hits)
            or r['context_mode']!='oracle' or r['retrieval_config']!=config or r['outcome'] not in OUTCOMES
            or r['prompt_version']!=base['prompt_version'] or r['prompt']!=bundle.prompt or r['system_instruction']!=bundle.system_instruction
            or r['prompt_sha256']!=bundle.prompt_sha256 or r['sources']!=list(bundle.sources) or r['retrieval_metrics']!=coverage(q,hits)):
            raise ValueError('Oracle trace mismatch: '+q['question_id'])

def load_run(root,cat,qs,plans,base,config):
    dest=run_dir(root,cat);records,m=h.checkpoint_records(dest,base,qs)
    if not m['completed']: raise ValueError('Complete all 15 oracle records first.')
    validate_records(qs,records,plans,base,config)
    paths=[root/'config/oracle_protocol.json',dest/'manifest.json',dest/'responses.jsonl',dest/'summary.csv']
    return records,{p.relative_to(root).as_posix():ev.sha(p) for p in paths}

def prepare(root,cat,qs,records,fp):
    dest=review_dir(root,cat);dest.mkdir(parents=True,exist_ok=True)
    if (dest/'generation_review.csv').exists(): raise ValueError('Review exists; do not overwrite.')
    ev.write_csv(dest/'generation_review.csv',ev.review_rows(qs,records))
    (dest/'review_packet.md').write_text(ev.packet(qs,records).replace('# Step 16 — generation review packet','# Oracle generation review packet',1),encoding='utf-8')
    ev.write_json(dest/'review_manifest.json',dict(split='test',category=cat,run_id=run_dir(root,cat).name,questions=len(qs),context_mode='oracle',input_hashes=fp,review_packet_sha256=ev.sha(dest/'review_packet.md')))
    print('ORACLE REVIEW PREPARED:',dest)

def paired_row(q,base_record,base_row,oracle_record,oracle_row):
    row=dict(question_id=q['question_id'],category=q['category'])
    for mode,r,g in [('retrieved',base_record,base_row),('oracle',oracle_record,oracle_row)]:
        for key in ('end_to_end_correctness','answer_correctness','end_to_end_status_accuracy','status_accuracy','faithfulness','hallucinated_response','citation_accuracy','context_relevance','contract_success','parsed_response'):
            row[mode+'_'+key]=g[key]
        row[mode+'_status']=g['response_status'];row[mode+'_outcome']=r['outcome'];row[mode+'_source_count']=r['source_count'];row[mode+'_context_words']=r['context_words']
        row[mode+'_evidence_coverage']=r['retrieval_metrics']['evidence_coverage_at_k']
        row[mode+'_complete_evidence']=r['retrieval_metrics']['complete_evidence_at_k']
        row[mode+'_prompt_tokens']=((r.get('generation') or {}).get('usage') or {}).get('prompt_token_count')
    row['correctness_delta']=oracle_row['end_to_end_correctness']-base_row['end_to_end_correctness']
    row['status_delta']=oracle_row['end_to_end_status_accuracy']-base_row['end_to_end_status_accuracy']
    return row

def finalize(root,cat,qs,records,fp,baseline):
    dest=review_dir(root,cat);m=ev.read_json(dest/'review_manifest.json')
    if m['input_hashes']!=fp or m['category']!=cat or m['context_mode']!='oracle' or m['run_id']!=run_dir(root,cat).name or m['questions']!=len(qs) or m['review_packet_sha256']!=ev.sha(dest/'review_packet.md'): raise ValueError('Oracle review input changed.')
    rows,audits=validate_reviews(qs,records,ev.read_csv(dest/'generation_review.csv'))
    pairs=[paired_row(q,*baseline[q['question_id']],r,g) for q,r,g in zip(qs,records,rows)]
    for name,data in [('generation_per_question.csv',rows),('generation_summary.csv',[dict(category=cat,**summarize(rows))]),('oracle_paired_comparison.csv',pairs)]: ev.write_csv(dest/name,data)
    atomic_text(dest/'generation_claim_audit.jsonl',''.join(json.dumps(a,ensure_ascii=False,allow_nan=False)+'\n' for a in audits))
    names=['generation_review.csv','generation_per_question.csv','generation_summary.csv','oracle_paired_comparison.csv','generation_claim_audit.jsonl']
    ev.write_json(dest/'generation_metrics_manifest.json',dict(split='test',category=cat,context_mode='oracle',questions=len(qs),input_hashes=fp,output_hashes={n:ev.sha(dest/n) for n in names}))
    print(f'ORACLE EVALUATION FINALIZED — {len(rows)} questions; no API calls.')

def consolidate(root,allq,baseline,plans,config,protocol):
    rows=[]; pairs=[]; input_hashes={}
    for cat,qs in allq.items():
        base=manifest_base(root,cat,protocol);records,fp=load_run(root,cat,qs,plans,base,config)
        dest=review_dir(root,cat);m=ev.read_json(dest/'generation_metrics_manifest.json')
        if m['input_hashes']!=fp or m['category']!=cat or m['context_mode']!='oracle' or m['questions']!=len(qs): raise ValueError('Oracle finalization mismatch.')
        for n,d in m['output_hashes'].items():
            if ev.sha(dest/n)!=d: raise ValueError('Oracle metric artifact changed.')
        input_hashes[(dest/'generation_metrics_manifest.json').relative_to(root).as_posix()]=ev.sha(dest/'generation_metrics_manifest.json')
        g,_=validate_reviews(qs,records,ev.read_csv(dest/'generation_review.csv'));rows+=g
        pairs += [paired_row(q,*baseline[q['question_id']],r,a) for q,r,a in zip(qs,records,g)]
    summary=[]
    for cat in ('overall',*h.CATEGORIES):
        b=[v[1] for v in baseline.values() if cat=='overall' or v[1]['category']==cat];o=[r for r in rows if cat=='overall' or r['category']==cat]
        for mode,data in [('retrieved',b),('oracle',o)]: summary.append(dict(category=cat,context_mode=mode,**summarize(data)))
    dest=root/'outputs/oracle_evaluation';dest.mkdir(parents=True,exist_ok=True)
    ev.write_csv(dest/'oracle_paired_comparison.csv',pairs);ev.write_csv(dest/'oracle_summary.csv',summary)
    ev.write_json(dest/'oracle_metrics_manifest.json',dict(questions=len(pairs),oracle_protocol_sha256=ev.sha(root/'config/oracle_protocol.json'),input_hashes=input_hashes,output_hashes={n:ev.sha(dest/n) for n in ('oracle_paired_comparison.csv','oracle_summary.csv')}))
    print('ORACLE COMPARISON COMPLETE — 60 paired records; no API calls.')
    return pairs,summary

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--category',choices=h.CATEGORIES)
    g=p.add_mutually_exclusive_group(required=True)
    for option in ('plan','live','resume','prepare','finalize','compare'): g.add_argument('--'+option,action='store_true')
    a=p.parse_args()
    if not(a.plan or a.compare) and not a.category: p.error('--category is required for category operations')
    allq,baseline,plans,config,protocol=inputs(ROOT);freeze(ROOT,protocol)
    if a.plan:
        for cat,qs in allq.items(): print(cat, len(qs), 'questions;',sum(len(plans[q['question_id']]) for q in qs),'oracle chunks')
        print('Oracle protocol frozen; 60 questions planned; no API calls.');return 0
    if a.compare: consolidate(ROOT,allq,baseline,plans,config,protocol);return 0
    cat=a.category;qs=allq[cat];base=manifest_base(ROOT,cat,protocol)
    if a.live or a.resume:
        from src.generation.rag_pipeline import RAGPipeline
        from src.generation.gemini_client import GeminiClient
        # No retriever/index loaded or queried: only config metadata is passed.
        pipeline=RAGPipeline(SimpleNamespace(config=config),GeminiClient.from_project(ROOT))
        try: return 0 if run(ROOT,cat,qs,plans,base,pipeline,resume=a.resume) else 1
        finally: pipeline.close()
    records,fp=load_run(ROOT,cat,qs,plans,base,config)
    if a.prepare: prepare(ROOT,cat,qs,records,fp)
    else: finalize(ROOT,cat,qs,records,fp,baseline)
    return 0

if __name__=='__main__': sys.exit(main())
