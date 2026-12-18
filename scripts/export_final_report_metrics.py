"""Optional Step 27 supplement. Read verified local artifacts; no model calls or changes to frozen files."""
from pathlib import Path
import json, sys, csv
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts import evaluate_heldout as held
from scripts import evaluate_generation as ev
from scripts.demo_support import qa_anchor, read_anchored
from src.evaluation.retrieval_metrics import METRIC_COLUMNS, evaluate_query, macro_average

def fmt(v): return 'N/A' if v is None or v=='' else f'{float(v):.4f}'
def run():
    report,snapshot=qa_anchor(ROOT)
    def anchored(name): return read_anchored(ROOT,snapshot,name)
    frozen=json.loads(anchored(held.FREEZE))
    config=json.loads(anchored('config/retrieval_config.json'))['selected_configuration']
    if config['top_k']<10:
        ks=[k for k in (1,3,5,10) if k<=config['top_k']]
    else: ks=[1,3,5,10]
    if config['top_k'] not in ks: ks.append(config['top_k'])
    rows=[]
    for category in held.CATEGORIES:
        qs=held.load_category(ROOT,category,frozen)
        records,fp=held.load_review_inputs(ROOT,category,qs,held.base_manifest(ROOT,category,frozen))
        dest='outputs/generation_evaluation/'+held.RUN_IDS[category]+'/'
        manifest=json.loads(anchored(dest+'generation_metrics_manifest.json'))
        if manifest['input_hashes']!=fp: raise ValueError('Finalised run and metrics disagree')
        for name,digest in manifest['output_hashes'].items():
            if ev.sha(ROOT/dest/name)!=digest: raise ValueError('Finalised output changed: '+name)
        for q,r in zip(qs,records):
            for k in sorted(ks): rows.append(evaluate_query(q,r['retrieved_chunks'],k))
    if len(rows)!=60*len(ks): raise ValueError('Unexpected test count')
    dev=list(csv.DictReader(anchored('outputs/metrics/comparison_metric_summary.csv').decode('utf-8-sig').splitlines()))
    opt=list(csv.DictReader(anchored('outputs/metrics/retrieval_optimization_summary.csv').decode('utf-8-sig').splitlines()))
    chosen=[r for r in opt if r['category']=='overall' and r['config_id']==config['config_id']]
    if len(chosen)!=1: raise ValueError('Missing selected configuration')
    m=['# Final report: locally verified retrieval and QA supplement','', 'No additional inference. Scores use the original qrels and requested K. Held-out prefixes are truncated from the frozen ranking; no new searches.','','## Selected retrieval configuration','', '```json',json.dumps(config,indent=2),'```','','## Development comparison (9 answerable questions)','', '| K | Metric | TF-IDF | FAISS | n |','|---:|---|---:|---:|---:|']
    for r in dev:
        if r['category']=='overall' and r['metric'] in METRIC_COLUMNS:
            m.append(f"| {r['k']} | {r['metric']} | {fmt(r['tfidf_mean'])} | {fmt(r['faiss_mean'])} | {r['n_applicable']} |")
    m+=['','## Selected development configuration metrics','', '| Metric | Value |','|---|---:|']
    for key in (*METRIC_COLUMNS,'no_answer_context_return_rate','mean_context_words','mean_returned_chunks'):
        m.append(f'| {key} | {fmt(chosen[0][key])} |')
    m+=['','## Formal held-out retrieval results (45 answerable questions)','', '| K | Precision | Recall | MRR | Doc precision | Doc recall | Doc MRR | Doc hit rate | Evidence coverage | Complete evidence |','|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    keys=('precision_at_k','recall_at_k','mrr_at_k','document_precision_at_k','document_recall_at_k','document_mrr_at_k','document_hit_rate_at_k','evidence_coverage_at_k','complete_evidence_at_k')
    for k in sorted(ks):
        subset=[r for r in rows if r['k']==k]
        m.append('| '+str(k)+' | '+' | '.join(fmt(macro_average(subset,key)) for key in keys)+' |')
    m+=['','## Quality assurance','',f"Status: {report['status']}",f"Test counts: {json.dumps(report['test_counts'])}",f"Timestamp (UTC): {report['timestamp_utc']}",f"Environment: Python {report['python']}; {report['platform']}", '']
    out=ROOT/'outputs'/'final_report';out.mkdir(parents=True,exist_ok=True)
    path=out/'verified_retrieval_qa_supplement.md';path.write_text('\n'.join(m),encoding='utf-8')
    print('Saved:',path)
if __name__=='__main__': run()
