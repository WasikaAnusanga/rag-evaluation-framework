"""Step 22: offline, paired failure diagnosis. No API calls or changes to frozen runs."""
from __future__ import annotations
import json, sys, argparse
from pathlib import Path
from collections import Counter
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import evaluate_oracle as o, evaluate_heldout as h, evaluate_generation as ev
from src.evaluation.generation_metrics import summarize
from src.evaluation.retrieval_metrics import evidence_group_coverage

FLAGS = ('incomplete_evidence','irrelevant_context_exposure','api_failure','invalid_response',
         'contract_failure','substantive_error','status_error','over_abstention',
         'unsupported_claim','contradicted_claim','invalid_citation','non_supporting_citation',
         'incomplete_claim_citation')
# Denominators are explicit; missing metrics never become successes or failures.
POLICY = 'diagnostic only; overlapping flags; exclusive paired correctness diagnosis; no held-out tuning'
DEST = 'outputs/failure_analysis/step22'
FILES = ('failure_per_question.csv','failure_by_condition.csv','failure_summary.csv',
         'failure_diagnosis_counts.csv','failure_evidence_groups.csv','failure_case_audit.jsonl')

def csv_equivalent(path, rows):
    expected = [{k:'' if v is None else str(v) for k,v in row.items()} for row in rows]
    if ev.read_csv(path) != expected:
        raise ValueError('Saved metrics disagree with recomputation: '+str(path))

def verify_hashes(root, hashes):
    for name, digest in hashes.items():
        if ev.sha(root/name) != digest:
            raise ValueError('Artifact checksum mismatch: '+name)

def load_verified(root):
    # Reuse all Step 21 baseline/trace/review validation without calling freeze or consolidate.
    for name in (h.FREEZE,'config/oracle_protocol.json'):
        if not (root/name).is_file(): raise ValueError('Complete Steps 17–21 first: '+name)
    allq, baseline, plans, config, protocol = o.inputs(root)
    if ev.read_json(root/'config/oracle_protocol.json') != protocol:
        raise ValueError('Oracle protocol changed; preserve frozen artifacts.')
    base_dir = root/'outputs/oracle_evaluation'
    manifest_path = base_dir/'oracle_metrics_manifest.json'
    m = ev.read_json(manifest_path)
    if m['questions'] != 60 or m['oracle_protocol_sha256'] != ev.sha(root/'config/oracle_protocol.json'):
        raise ValueError('Oracle comparison manifest mismatch.')
    if set(m['output_hashes']) != {'oracle_paired_comparison.csv','oracle_summary.csv'}:
        raise ValueError('Incomplete comparison hashes.')
    hashes = dict(protocol['input_hashes'])
    hashes['config/oracle_protocol.json'] = ev.sha(root/'config/oracle_protocol.json')
    verify_hashes(root, m['input_hashes'])
    verify_hashes(base_dir, m['output_hashes'])
    for name,digest in m['output_hashes'].items(): hashes[(base_dir/name).relative_to(root).as_posix()] = digest
    hashes[manifest_path.relative_to(root).as_posix()] = ev.sha(manifest_path)
    entries=[];pairs=[];oracle_rows=[];manifest_hashes={}
    for cat, qs in allq.items():
        records, fp = o.load_run(root,cat,qs,plans,o.manifest_base(root,cat,protocol),config)
        dest = o.review_dir(root,cat); mp = dest/'generation_metrics_manifest.json'; gm=ev.read_json(mp)
        if (gm['input_hashes']!=fp or gm['category']!=cat or gm['context_mode']!='oracle' or gm['questions']!=len(qs) or gm['split']!='test'):
            raise ValueError('Oracle review manifest mismatch.')
        required={'generation_review.csv','generation_per_question.csv','generation_summary.csv','oracle_paired_comparison.csv','generation_claim_audit.jsonl'}
        if set(gm['output_hashes'])!=required: raise ValueError('Oracle review hashes incomplete.')
        verify_hashes(dest,gm['output_hashes']);hashes.update(fp)
        for name,digest in gm['output_hashes'].items():hashes[(dest/name).relative_to(root).as_posix()]=digest
        manifest_hashes[mp.relative_to(root).as_posix()]=ev.sha(mp)
        g, audits = o.validate_reviews(qs,records,ev.read_csv(dest/'generation_review.csv'))
        csv_equivalent(dest/'generation_per_question.csv',g)
        csv_equivalent(dest/'generation_summary.csv',[dict(category=cat,**summarize(g))])
        if ev.read_jsonl(dest/'generation_claim_audit.jsonl')!=audits: raise ValueError('Oracle claim audit mismatch.')
        bdir=root/'outputs/generation_evaluation'/h.RUN_IDS[cat]
        original_records=[baseline[q['question_id']][0] for q in qs]
        original_rows, original_audits=o.validate_reviews(qs,original_records,ev.read_csv(bdir/'generation_review.csv'))
        if ev.read_jsonl(bdir/'generation_claim_audit.jsonl')!=original_audits: raise ValueError('Original claim audit mismatch.')
        catpairs=[]
        for q, br,bg,ba,orr,og,oa in zip(qs,original_records,original_rows,original_audits,records,g,audits):
            pair=o.paired_row(q,br,bg,orr,og);pairs.append(pair);catpairs.append(pair);oracle_rows.append(og)
            entries.append((q,br,bg,ba,orr,og,oa,pair))
        csv_equivalent(dest/'oracle_paired_comparison.csv',catpairs)
    if manifest_hashes!=m['input_hashes']:raise ValueError('Combined manifest does not cover all oracle reviews.')
    hashes.update(manifest_hashes)
    csv_equivalent(base_dir/'oracle_paired_comparison.csv',pairs)
    expected_summary=[]
    for cat in ('overall',*h.CATEGORIES):
        b=[v[1] for v in baseline.values() if cat=='overall' or v[1]['category']==cat]
        g=[v for v in oracle_rows if cat=='overall' or v['category']==cat]
        for mode,rows in [('retrieved',b),('oracle',g)]:expected_summary.append(dict(category=cat,context_mode=mode,**summarize(rows)))
    csv_equivalent(base_dir/'oracle_summary.csv',expected_summary)
    if len(entries)!=60 or len({e[0]['question_id'] for e in entries})!=60:raise ValueError('Expected 60 distinct pairs.')
    return entries,hashes

def flags(q, record, metrics):
    parsed=bool(metrics['parsed_response']); outcome=record['outcome']; rm=record['retrieval_metrics']
    def below_one(name):
        value=metrics[name];return None if value is None else int(value<1)
    return dict(incomplete_evidence=None if not q['has_answer'] else int(rm['complete_evidence_at_k']!=1),
        irrelevant_context_exposure=int(metrics['source_count']>metrics['relevant_source_count']),
        api_failure=int(outcome=='api_error'),invalid_response=int(outcome=='invalid_response'),
        contract_failure=int(outcome=='contract_failure'),
        substantive_error=below_one('answer_correctness'),status_error=below_one('status_accuracy'),
        over_abstention=metrics['over_abstention'],
        unsupported_claim=int(metrics['unsupported_claims']>0) if parsed else None,
        contradicted_claim=int(metrics['contradicted_claims']>0) if parsed else None,
        invalid_citation=below_one('citation_validity'),non_supporting_citation=below_one('citation_accuracy'),
        incomplete_claim_citation=below_one('claim_citation_coverage'))

def retrieval_outcome(q, record):
    rm=record['retrieval_metrics']
    if not q['has_answer']:return 'unanswerable_context_returned' if record['source_count'] else 'unanswerable_empty'
    if not rm['relevant_documents_retrieved']:return 'document_miss'
    if not rm['relevant_chunks_retrieved']:return 'passage_miss'
    if not rm['evidence_groups_covered']:return 'no_complete_evidence_group'
    if not rm['complete_evidence_at_k']:return 'partial_evidence'
    return 'complete_evidence'

def correctness_diagnosis(q, br,bg,orr,og):
    # Prioritize execution/contract problems rather than infer semantic causes from absent answers.
    if br['outcome']!='success' or orr['outcome']!='success':return 'execution_or_contract_limitation'
    b=bg['end_to_end_correctness'];a=og['end_to_end_correctness']
    if b==1:return 'correctness_maintained' if a==1 else 'oracle_regression'
    if a==1:
        if q['has_answer'] and br['retrieval_metrics']['complete_evidence_at_k']!=1:return 'recovered_with_missing_evidence'
        return 'recovered_without_annotated_evidence_gap'
    if a>b:return 'improved_but_incomplete'
    return 'persistent_substantive_error'

def transition(b,a):
    return 'improved' if a>b else 'degraded' if a<b else 'unchanged'

def analyse(entries):
    questions=[];conditions=[];groups=[];cases=[]
    for q,br,bg,ba,orr,og,oa,pair in entries:
        qid=q['question_id'];cat=q['category']
        bf=flags(q,br,bg);of=flags(q,orr,og)
        diagnosis=correctness_diagnosis(q,br,bg,orr,og)
        bc=evidence_group_coverage(q['evidence_groups'],br['retrieved_chunks']);oc=evidence_group_coverage(q['evidence_groups'],orr['retrieved_chunks'])
        if not all(oc.values()):raise ValueError('Incomplete oracle evidence: '+qid)
        for g in q['evidence_groups']:
            gid=g['group_id'];groups.append(dict(question_id=qid,category=cat,group_id=gid,required_claim=g['claim'],retrieved_covered=int(bc[gid]),oracle_covered=int(oc[gid]),
                required_versions=';'.join(sorted({a['python_version'] for a in g['alternatives']}))))
        row=dict(pair,expected_status=bg['expected_status'],retrieval_outcome=retrieval_outcome(q,br),
                 correctness_diagnosis=diagnosis,correctness_transition=transition(bg['end_to_end_correctness'],og['end_to_end_correctness']),
                 status_transition=transition(bg['end_to_end_status_accuracy'],og['end_to_end_status_accuracy']),
                 missing_evidence_groups=';'.join(k for k,v in bc.items() if not v),
                 retrieved_issue_count=sum(v==1 for v in bf.values()),oracle_issue_count=sum(v==1 for v in of.values()))
        questions.append(row)
        details={}
        for mode,r,g,a,f in [('retrieved',br,bg,ba,bf),('oracle',orr,og,oa,of)]:
            conditions.append(dict(question_id=qid,category=cat,context_mode=mode,**f,source_count=g['source_count'],relevant_source_count=g['relevant_source_count']))
            cited=set((r['response'] or {}).get('citations',[]));supported=set(a['supporting_citation_ids'])
            details[mode]=dict(outcome=r['outcome'],response=r['response'],flags=f,review_notes=a['review_notes'],
                unsupported_or_contradicted_claims=[c for c in a['claims'] if c['verdict']!='supported'],
                non_supporting_citations=sorted(cited-supported),contract_issues=r['contract_issues'],
                sources=[{k:s[k] for k in ('source_id','chunk_id','document_id','python_version','section_title','source_url')} for s in r['sources']])
        # All questions included so the audit is not restricted to adverse cases.
        cases.append(dict(question_id=qid,category=cat,question=q['question'],reference_answer=q['reference_answer'],
            correctness_diagnosis=diagnosis,missing_evidence_groups=row['missing_evidence_groups'],**details))
    summary=[];counts=[]
    for cat in ('overall',*h.CATEGORIES):
        selected=[r for r in questions if cat=='overall' or r['category']==cat]
        for mode in ('retrieved','oracle'):
            rows=[r for r in conditions if r['context_mode']==mode and (cat=='overall' or r['category']==cat)]
            for flag in FLAGS:
                valid=[r[flag] for r in rows if r[flag] is not None];n=sum(valid)
                summary.append(dict(category=cat,context_mode=mode,indicator=flag,count=n,applicable_n=len(valid),rate=n/len(valid) if valid else None))
        for field in ('correctness_diagnosis','correctness_transition','status_transition','retrieval_outcome'):
            for value,n in sorted(Counter(r[field] for r in selected).items()):
                counts.append(dict(category=cat,dimension=field,label=value,count=n,total=len(selected),rate=n/len(selected)))
    return questions,conditions,summary,counts,groups,cases

def run(root=ROOT):
    entries, hashes=load_verified(root);result=analyse(entries)
    dest=root/DEST;dest.mkdir(parents=True,exist_ok=True)
    for name, rows in zip(FILES,result):
        if name.endswith('.jsonl'):
            (dest/name).write_text(''.join(json.dumps(r,ensure_ascii=False,allow_nan=False)+'\n' for r in rows),encoding='utf-8')
        else:ev.write_csv(dest/name,rows)
    hashes['scripts/diagnose_failures.py']=ev.sha(root/'scripts/diagnose_failures.py')
    ev.write_json(dest/'failure_analysis_manifest.json',dict(split='test',questions=60,condition_rows=120,policy=POLICY,
        input_hashes=hashes,output_hashes={n:ev.sha(dest/n) for n in FILES},api_calls=0))
    print('FAILURE DIAGNOSIS COMPLETE — 60 pairs; 120 condition records; no API calls.')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.parse_args();run()
