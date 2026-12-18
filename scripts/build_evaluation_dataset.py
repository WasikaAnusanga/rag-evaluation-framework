"""Step 6: build independently specified, locally verified RAG evaluation data.
Run from project root: python scripts/build_evaluation_dataset.py --prepare
After review: python scripts/build_evaluation_dataset.py --finalize --confirm-reviewed
"""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/evaluation'
PROCESSED = ROOT / 'data/processed'
SPECS = DATA / 'question_specs.json'
BLOCKS = PROCESSED / 'document_blocks.jsonl'
CHUNKS = PROCESSED / 'document_chunks.jsonl'
DOCS = PROCESSED / 'cleaned_documents.jsonl'
REVIEW = DATA / 'evidence_review.csv'
QUESTIONS = DATA / 'question_review.csv'
STATE = DATA / 'review_manifest.json'
CATS = ('fully_answerable','partially_answerable','unanswerable','conflicting')


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]


def write_jsonl(path, rows):
    path.write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows), encoding='utf-8')


def write_csv(path, rows, fields):
    with path.open('w', newline='', encoding='utf-8-sig') as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path):
    with path.open(newline='', encoding='utf-8-sig') as fh:
        return list(csv.DictReader(fh))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fingerprints():
    return {p.name:digest(p) for p in (SPECS, BLOCKS, CHUNKS, DOCS)}


def load_inputs():
    specs = json.loads(SPECS.read_text(encoding='utf-8'))
    blocks = read_jsonl(BLOCKS)
    chunks = read_jsonl(CHUNKS)
    docs = read_jsonl(DOCS)
    assert len(specs)==72 and len({q['question_id'] for q in specs})==72
    assert len({q['question'].strip().casefold() for q in specs})==72
    for split, n in [('test',15),('dev',3)]:
        assert Counter(q['category'] for q in specs if q['split']==split)=={c:n for c in CATS}
    assert len(docs)==16 and len({d['document_id'] for d in docs})==16
    assert len({b['block_id'] for b in blocks})==len(blocks)
    assert len({c['chunk_id'] for c in chunks})==len(chunks)
    return specs, blocks, chunks, docs


def normalized(text):
    return ' '.join(text.split())


def anchor_matches(block, hint):
    if not hint:
        return True
    # Sphinx often prefixes methods with the owning class in their anchor.
    return hint.casefold() in (str(block.get('source_anchor') or '')+' '+str(block.get('api_definition') or '')).casefold()


def candidates(requirement, blocks):
    pool = [b for b in blocks if b['document_id']==requirement['document_id']]
    kind = requirement['block_type']
    hint = requirement['anchor_hint']
    rx = re.compile(requirement['pattern'], re.I)
    exact = [b for b in pool if (not kind or b['block_type']==kind) and rx.search(normalized(b['text']))]
    anchored = [b for b in exact if anchor_matches(b,hint)]
    if anchored:
        return [(b,'pattern_and_anchor',1) for b in anchored]
    if exact:
        # A mismatched anchor must be checked, not automatically accepted.
        return [(b,'pattern_only',0 if hint else 1) for b in exact]
    local = [b for b in pool if hint and anchor_matches(b,hint)]
    if local:
        return [(b,'anchor_only',0) for b in local[:40]]
    # Simple string cues for locating alternatives; not the retriever under evaluation.
    words = set(re.findall(r'[a-zA-Z_]{4,}',requirement['claim'].lower()))
    ordered = sorted(pool,key=lambda b:(-sum(w in b['text'].lower() for w in words), b['block_order']))
    return [(b,'manual_review',0) for b in ordered[:12]]


REVIEW_FIELDS = ['question_id','group_id','claim','document_id','block_id','match_type','selected','word_start','word_end','source_anchor','api_definition','citation_url','text']
QUESTION_FIELDS = ['question_id','split','category','question','reference_answer','missing_information','absence_search_terms','absence_term_hits','approved']


def prepare(specs, blocks, chunks, docs):
    if REVIEW.exists() or QUESTIONS.exists():
        raise SystemExit('Review files already exist. Keep them to preserve edits. To regenerate, back up and remove evidence_review.csv, question_review.csv, and review_manifest.json first.')
    DATA.mkdir(parents=True,exist_ok=True)
    by_doc = defaultdict(list)
    for b in blocks:
        by_doc[b['document_id']].append(b)
    rows=[]; qrows=[]; unresolved=[]
    for q in specs:
        qid=q['question_id']
        hits=[]
        for term in q['absence_search_terms']:
            hits.extend(f"{term}: {d['document_id']}" for d in docs if term.casefold() in d['text'].casefold())
        qrows.append(dict(question_id=qid,split=q['split'],category=q['category'],question=q['question'],reference_answer=q['reference_answer'],missing_information=' | '.join(q['missing_information']),absence_search_terms=' | '.join(q['absence_search_terms']),absence_term_hits=' | '.join(hits),approved='0'))
        for i, req in enumerate(q['evidence_requirements'],1):
            gid=f'{qid}_g{i:02}'
            matches=candidates(req,by_doc[req['document_id']])
            if not any(selected for _,_,selected in matches):
                unresolved.append(gid)
            for b, match_type, selected in matches:
                # Use the entire source block to retain qualifiers. Reviewer can narrow word ranges.
                rows.append(dict(question_id=qid,group_id=gid,claim=req['claim'],document_id=b['document_id'],block_id=b['block_id'],match_type=match_type,selected=selected,word_start=0,word_end=len(b['text'].split()),source_anchor=b.get('source_anchor') or '',api_definition=b.get('api_definition') or '',citation_url=b['citation_url'],text=b['text']))
    write_csv(REVIEW,rows,REVIEW_FIELDS)
    write_csv(QUESTIONS,qrows,QUESTION_FIELDS)
    STATE.write_text(json.dumps({'fingerprints':fingerprints(),'status':'pending_human_review','questions':len(specs),'evidence_groups':sum(len(q['evidence_requirements']) for q in specs),'initially_unresolved_groups':unresolved},indent=2),encoding='utf-8')
    print('REVIEW FILES CREATED (not final labels)')
    print('Questions:',len(specs),' | Evidence groups:',sum(len(q['evidence_requirements']) for q in specs))
    print('Groups without preselected evidence:',len(unresolved),', '.join(unresolved))
    print('Review question_review.csv and evidence_review.csv; then finalize.')


def selected_value(value):
    if str(value).strip().lower() in ('1','true','yes'): return True
    if str(value).strip().lower() in ('0','false','no',''): return False
    raise ValueError(f'Invalid approval/selection value: {value!r}')


def chunks_for_span(span, block_index):
    """Return overlapping chunks, and chunks individually covering the whole span."""
    supporting=[]; complete=[]; covered=set()
    for cid,start,end in block_index[span['block_id']]:
        a=max(start,span['word_start']); z=min(end,span['word_end'])
        if a<z:
            supporting.append(cid)
            covered.update(range(a,z))
            if a==span['word_start'] and z==span['word_end']:
                complete.append(cid)
    if covered!=set(range(span['word_start'],span['word_end'])):
        raise ValueError(f'Chunk evidence coverage missing for {span["block_id"]}')
    return sorted(set(supporting)),sorted(set(complete))


def finalize(specs, blocks, chunks, docs):
    state=json.loads(STATE.read_text(encoding='utf-8'))
    if state['fingerprints']!=fingerprints():
        raise ValueError('Corpus or specifications changed since preparation. Review must be regenerated.')
    by_id={b['block_id']:b for b in blocks}
    by_question={q['question_id']:q for q in specs}
    qreviews=read_csv(QUESTIONS)
    if len(qreviews)!=len(specs) or {r['question_id'] for r in qreviews}!=set(by_question):
        raise ValueError('Question review IDs must exactly match the specifications.')
    for r in qreviews:
        q=by_question[r['question_id']]
        if any(r[k]!=q[k] for k in ('split','category','question')):
            raise ValueError(f'Question metadata was changed: {r["question_id"]}')
        if not selected_value(r['approved']):
            raise ValueError(f'Question not approved: {r["question_id"]}')
        if not r['reference_answer'].strip():
            raise ValueError(f'Empty reference answer: {r["question_id"]}')
        if any(term.casefold() in d['text'].casefold() for term in q['absence_search_terms'] for d in docs):
            raise ValueError(f'Absence check requires specification revision: {r["question_id"]}')
    qreview_by_id={r['question_id']:r for r in qreviews}
    group_specs={f'{q["question_id"]}_g{i:02}':(q,req) for q in specs for i,req in enumerate(q['evidence_requirements'],1)}
    chosen=defaultdict(list)
    index=defaultdict(list)
    for c in chunks:
        for s in c['block_spans']:
            index[s['block_id']].append((c['chunk_id'],s['word_start'],s['word_end']))
    for row in read_csv(REVIEW):
        if not selected_value(row['selected']): continue
        gid=row['group_id']
        if gid not in group_specs or row['question_id']!=group_specs[gid][0]['question_id']:
            raise ValueError(f'Unknown or mismatched group {gid}')
        req=group_specs[gid][1]
        b=by_id[row['block_id']]
        if b['document_id']!=req['document_id'] or b['document_id']!=row['document_id']:
            raise ValueError(f'Wrong document for group {gid}')
        words=b['text'].split(); start=int(row['word_start']); end=int(row['word_end'])
        if not 0<=start<end<=len(words): raise ValueError(f'Invalid span {gid}')
        # Keep the exact cleaned source block, not text entered in the review spreadsheet.
        span=dict(block_id=b['block_id'],document_id=b['document_id'],python_version=b['python_version'],word_start=start,word_end=end,citation_url=b['citation_url'],api_definition=b.get('api_definition'),text=' '.join(words[start:end]),source_block_text=b['text'])
        support,complete=chunks_for_span(span,index)
        span['supporting_chunk_ids']=support
        span['complete_chunk_ids']=complete
        if any((s['block_id'],s['word_start'],s['word_end'])==(span['block_id'],start,end) for s in chosen[gid]):
            continue
        chosen[gid].append(span)
    missing=sorted(set(group_specs)-set(chosen))
    if missing: raise ValueError('Unresolved evidence groups: '+', '.join(missing))
    results=[]
    for q in specs:
        groups=[]
        for i,req in enumerate(q['evidence_requirements'],1):
            gid=f'{q["question_id"]}_g{i:02}'
            groups.append(dict(group_id=gid,claim=req['claim'],alternatives=chosen[gid]))
        relevant_docs=sorted({a['document_id'] for g in groups for a in g['alternatives']})
        # Chunk qrels are evidence-overlap labels, not exhaustive judgments of every possible relevant passage.
        relevant_chunks=sorted({cid for g in groups for a in g['alternatives'] for cid in a['supporting_chunk_ids']})
        complete_chunks=sorted({cid for g in groups for a in g['alternatives'] for cid in a['complete_chunk_ids']})
        results.append(dict(question_id=q['question_id'],split=q['split'],category=q['category'],question=q['question'],reference_answer=qreview_by_id[q['question_id']]['reference_answer'],expected_behavior=q['expected_behavior'],missing_information=q['missing_information'],relevant_document_ids=relevant_docs,relevant_chunk_ids=relevant_chunks,complete_evidence_chunk_ids=complete_chunks,evidence_groups=groups,has_answer=bool(groups),label_status='reviewed'))
    for split,name in [('test','questions.jsonl'),('dev','development_questions.jsonl')]:
        write_jsonl(DATA/name,[r for r in results if r['split']==split])
    metrics=ROOT/'outputs/metrics'; metrics.mkdir(parents=True,exist_ok=True)
    summary=[]
    for split in ('test','dev'):
        for cat in CATS:
            subset=[r for r in results if r['split']==split and r['category']==cat]
            summary.append(dict(split=split,category=cat,questions=len(subset),evidence_groups=sum(len(r['evidence_groups']) for r in subset),questions_with_evidence=sum(r['has_answer'] for r in subset)))
    write_csv(metrics/'evaluation_dataset_summary.csv',summary,['split','category','questions','evidence_groups','questions_with_evidence'])
    manifest={'status':'reviewed','test_questions':60,'development_questions':12,'fingerprints':fingerprints(),'review_hashes':{p.name:digest(p) for p in (REVIEW,QUESTIONS)},'output_hashes':{n:digest(DATA/n) for n in ('questions.jsonl','development_questions.jsonl')},'qrels_definition':'Evidence-overlap chunk labels and supporting document labels; not exhaustive corpus relevance judgments. All evidence groups are required; alternatives within a group are OR. Unanswerable cases have empty qrels.','conflict_scope':'Version-dependent differences, including changed defaults and API availability; not unresolved same-version contradictions.'}
    (DATA/'evaluation_manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print('EVALUATION DATASET SUCCESSFUL')
    print('Final test questions: 60 | Development questions: 12')
    print('All evidence groups resolved; review and corpus hashes recorded.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--prepare',action='store_true')
    mode.add_argument('--finalize',action='store_true')
    parser.add_argument('--confirm-reviewed',action='store_true')
    args=parser.parse_args()
    specs,blocks,chunks,docs=load_inputs()
    if args.prepare: prepare(specs,blocks,chunks,docs)
    else:
        if not args.confirm_reviewed: parser.error('--finalize requires --confirm-reviewed after human verification')
        finalize(specs,blocks,chunks,docs)


if __name__=='__main__': main()
