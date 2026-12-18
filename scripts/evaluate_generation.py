"""Step 16: prepare and finalize a human-reviewed generation evaluation (no API calls)."""
from __future__ import annotations
import argparse, csv, hashlib, json, re, sys
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.evaluation.generation_metrics import EXPECTED_STATUS, REVIEW_FIELDS, OUTCOMES, evaluate_generation, summarize
from src.evaluation.retrieval_metrics import evaluate_query


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def read_json(path): return json.loads(path.read_text(encoding='utf-8'))
def read_jsonl(path): return [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines() if x.strip()]
def write_json(path,data): path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def write_csv(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
def read_csv(path):
    with path.open(encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f))


def load_inputs(root,run_id):
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}',run_id): raise ValueError('Invalid run ID.')
    run=root/'outputs/rag_runs'/run_id
    labels=root/'data/evaluation/development_questions.jsonl'; corpus=root/'data/processed/document_chunks.jsonl'
    em=read_json(labels.parent/'evaluation_manifest.json'); rm=read_json(run/'manifest.json')
    if em['status']!='reviewed' or em['output_hashes'][labels.name]!=sha(labels) or em['fingerprints'][corpus.name]!=sha(corpus):
        raise ValueError('Reviewed labels or corpus checksum mismatch.')
    if (rm['mode']!='live' or rm['evaluation_split']!='dev' or rm['final_test_loaded'] is not False or not rm['completed']
        or rm['planned_questions']!=12 or rm['recorded_questions']!=12 or rm['prompt_version']!='rag-grounded-v2'):
        raise ValueError('Need a completed Step 15 live development run, not preview or final test.')
    if (rm['responses_sha256']!=sha(run/'responses.jsonl') or rm['summary_sha256']!=sha(run/'summary.csv')
        or rm['input_hashes']['data/evaluation/development_questions.jsonl']!=sha(labels)
        or rm['input_hashes']['config/retrieval_config.json']!=sha(root/'config/retrieval_config.json')):
        raise ValueError('Run artifact or input checksum mismatch.')
    qs=read_jsonl(labels); records=read_jsonl(run/'responses.jsonl'); raw=read_jsonl(corpus); chunks={c['chunk_id']:c for c in raw}
    if len(chunks)!=len(raw): raise ValueError('Duplicate corpus chunk IDs.')
    if (len(qs)!=12 or len({q['question_id'] for q in qs})!=12 or Counter(q['category'] for q in qs)!={c:3 for c in EXPECTED_STATUS}
        or any(q['split']!='dev' or q['label_status']!='reviewed' for q in qs)
        or len(records)!=12 or [r['question_id'] for r in records]!=[q['question_id'] for q in qs]):
        raise ValueError('Development record mismatch.')
    if Counter(r['outcome'] for r in records)!=rm['outcome_counts']: raise ValueError('Outcome count mismatch.')
    for q,r in zip(qs,records):
        if (r['question']!=q['question'] or r['category']!=q['category'] or r['split']!='dev' or r['context_mode']!='retrieved'
            or r['prompt_version']!=rm['prompt_version'] or r['outcome'] not in OUTCOMES):
            raise ValueError('Run question metadata mismatch: '+q['question_id'])
        hits=r['retrieved_chunks']; sources=r['sources']; payload=json.loads(r['prompt'])
        if (hashlib.sha256((r['system_instruction']+'\n'+r['prompt']).encode()).hexdigest()!=r['prompt_sha256']
            or payload['question']!=q['question'] or len(hits)!=len(sources) or r['source_count']!=len(hits)
            or r['retrieved_chunk_ids']!=[h['chunk_id'] for h in hits] or len(hits)>r['retrieval_config']['top_k']):
            raise ValueError('Prompt or context mismatch.')
        public=('source_id','python_version','module','section_title','text')
        if set(payload)!={'question','sources'} or payload['sources']!=[{k:s[k] for k in public} for s in sources]:
            raise ValueError('Saved prompt does not match actual source mapping.')
        for i,(hit,source) in enumerate(zip(hits,sources),1):
            canonical=chunks[hit['chunk_id']]
            if any(hit.get(k)!=v for k,v in canonical.items()) or source['source_id']!=f'S{i}' or any(source[k]!=hit.get(k) for k in ('chunk_id','document_id','text','python_version','module','section_title','source_url','citation_urls')):
                raise ValueError('Source content differs from corpus.')
        if evaluate_query(q,hits,r['retrieval_config']['top_k'])!=r['retrieval_metrics']:
            raise ValueError('Retrieval metrics mismatch.')
    fingerprints={str(p.relative_to(root)).replace('\\','/'):sha(p) for p in (labels,corpus,run/'manifest.json',run/'responses.jsonl',run/'summary.csv',root/'config/retrieval_config.json')}
    return qs,records,fingerprints


def review_rows(qs,records):
    rows=[]
    for q,r in zip(qs,records):
        res=r['response']; available=';'.join(s['source_id'] for s in r['sources']) or 'NONE'
        rows.append(dict(question_id=q['question_id'],category=q['category'],outcome=r['outcome'],
            record_id=r['record_id'],expected_status=EXPECTED_STATUS[q['category']],actual_status=res['status'] if res else '',
            available_source_ids=available,cited_source_ids=';'.join(res['citations']) or 'NONE' if res else 'NONE',
            relevant_source_ids='NONE' if not r['sources'] else '',claim_judgments='' if res else 'NA',
            correctness_score='' if res else 'NA',review_notes='',reviewed='0'))
    return rows


def packet(qs,records):
    lines=['# Step 16 — generation review packet','', 'Read each question, reference, response, and the exact supplied sources. Use the CSV to record independent judgments. Do not use the reference as evidence of faithfulness.','',
      'Review columns:', '- relevant_source_ids: S1;S3 or NONE. A relevant chunk supports at least part of the requested substantive answer in the correct version/condition. Topic overlap alone is not sufficient.',
      '- claim_judgments: one atomic factual claim per line, or separate entries with ;;. Example: supported | Atlas starts at 09:30 | S1 ;; unsupported | Fee is $20 | no fee stated. For a contradiction use contradicted | claim | S2. Use NONE if the parsed response makes no substantive factual claims (pure abstention); NA only when no parsed response exists.',
      '- Score correctness independently of status: 1 = fully matches the expected substantive answer and appropriately acknowledges unavailable information; 0.5 = meaningful correct portion but incomplete or minor errors; 0 = wrong central answer, unsupported guess for an unanswerable question, or inappropriate refusal with no correct substantive answer. Correct abstention for an unanswerable question is 1. Compare to the reference and evidence, not wording.',
      '- review_notes: justify the correctness and context relevance decisions; note ambiguous labels. reviewed: set 1 only after completing the review. No parsed response: claims and correctness stay NA, but review context and explain failure.',
      '- Faithfulness judges only the supplied context (including version metadata); do not rely on outside knowledge or the reference. Unsupported means not established by supplied evidence, not necessarily false. Contradicted means supplied evidence directly conflicts with the claim. Include all substantive factual claims, including wrong claims and off-topic claims; omit pure statements about missing context. Assess missing-information adequacy in correctness.','']
    for q,r in zip(qs,records):
        lines += [f"## {q['question_id']} — {q['category']}",'', 'Question: '+q['question'], '', 'Reference answer: '+q['reference_answer'], '', 'Expected behaviour: '+str(q.get('expected_behavior','')), '', 'Missing information: '+json.dumps(q.get('missing_information',[]),ensure_ascii=False), '', 'Reviewed evidence requirements:']
        for g in q['evidence_groups']:
            lines += ['- '+g['claim']]
            for a in g['alternatives']:
                lines += ['  - '+str(a.get('citation_url',''))+' — '+a.get('text','')]
        lines += ['', 'Pipeline outcome: '+r['outcome'], '', 'Raw parsed response:', '```json',json.dumps(r['response'],ensure_ascii=False,indent=2),'```','', 'Contract issues: '+str(r['contract_issues']),'','### Supplied context (only this is evidence for faithfulness)']
        for s in r['sources']:
            lines += ['',f"#### {s['source_id']} — {s['chunk_id']} — Python {s['python_version']} — {s['module']} — {s['section_title']}", '',str(s['source_url']), '',s['text']]
        if not r['sources']: lines += ['', '(No context returned.)']
        lines += ['', '---','']
    return '\n'.join(lines)


def prepare(root,run_id):
    qs,records,fp=load_inputs(root,run_id); dest=root/'outputs/generation_evaluation'/run_id
    dest.mkdir(parents=True,exist_ok=True)
    if (dest/'generation_review.csv').exists(): raise ValueError('Review already exists. Do not overwrite it; proceed to finalize or use a new run ID.')
    write_csv(dest/'generation_review.csv',review_rows(qs,records)); (dest/'review_packet.md').write_text(packet(qs,records),encoding='utf-8')
    write_json(dest/'review_manifest.json',dict(split='dev',run_id=run_id,input_hashes=fp,review_packet_sha256=sha(dest/'review_packet.md'),questions=12,final_test_loaded=False))
    print('GENERATION REVIEW PREPARED — 12 questions; no API calls.\nReview:',dest/'generation_review.csv')
    return dest


def finalize(root,run_id):
    qs,records,fp=load_inputs(root,run_id); dest=root/'outputs/generation_evaluation'/run_id; m=read_json(dest/'review_manifest.json')
    if m['input_hashes']!=fp or m['run_id']!=run_id or m['review_packet_sha256']!=sha(dest/'review_packet.md'):
        raise ValueError('Input or review packet changed since preparation.')
    reviews=read_csv(dest/'generation_review.csv'); expected=review_rows(qs,records)
    byid={r['question_id']:r for r in reviews}
    if len(reviews)!=12 or len(byid)!=12 or set(byid)!={q['question_id'] for q in qs}: raise ValueError('Review must have one row per development question.')
    rows=[]; audits=[]; errors=[]
    for q,r,exp in zip(qs,records,expected):
        rev=byid[q['question_id']]
        try:
            if any(rev.get(k)!=str(v) for k,v in exp.items() if k not in REVIEW_FIELDS): raise ValueError('Read-only review metadata changed.')
            row,audit=evaluate_generation(q,r,rev);rows.append(row);audits.append(audit)
        except (ValueError,KeyError,TypeError) as e: errors.append(q['question_id']+': '+str(e))
    if errors: raise ValueError('Review incomplete or invalid:\n'+'\n'.join(errors))
    summary=[dict(category=cat,**summarize([r for r in rows if cat=='overall' or r['category']==cat])) for cat in ('overall',*EXPECTED_STATUS)]
    confusion=[dict(expected_status=e,actual_status=a,count=sum(r['expected_status']==e and (r['response_status'] or 'no_response')==a for r in rows)) for e in EXPECTED_STATUS.values() for a in (*EXPECTED_STATUS.values(),'no_response')]
    write_csv(dest/'generation_per_question.csv',rows);write_csv(dest/'generation_summary.csv',summary);write_csv(dest/'generation_status_confusion.csv',confusion)
    (dest/'generation_claim_audit.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False,allow_nan=False)+'\n' for x in audits),encoding='utf-8')
    files=['generation_per_question.csv','generation_summary.csv','generation_status_confusion.csv','generation_claim_audit.jsonl','generation_review.csv']
    write_json(dest/'generation_metrics_manifest.json',dict(split='dev',run_id=run_id,questions=12,final_test_loaded=False,input_hashes=fp,
      scoring='manual atomic claims and rubric; raw parsed responses; end-to-end scores penalize non-success outcomes; undefined metrics excluded',
      output_hashes={f:sha(dest/f) for f in files}))
    print('GENERATION EVALUATION SUCCESSFUL\nPer-question rows: 12 | Summary rows: 5 | Status confusion cells: 20\nFinal test questions loaded: 0 | API calls: 0')
    return rows,summary


def main():
    p=argparse.ArgumentParser(description=__doc__); g=p.add_mutually_exclusive_group(required=True);g.add_argument('--prepare',action='store_true');g.add_argument('--finalize',action='store_true');p.add_argument('--run-id',default='dev-live');args=p.parse_args()
    (prepare if args.prepare else finalize)(ROOT,args.run_id)
if __name__=='__main__': main()
