"""Step 25: read-only saved results and isolated interactive RAG requests."""
from __future__ import annotations
from collections import Counter
from dataclasses import asdict
from pathlib import Path
import hashlib
import io
import json
import os
import pandas as pd

CATEGORIES = ('fully_answerable', 'partially_answerable', 'unanswerable', 'conflicting')
VIS = 'outputs/visualisations/step23'
QA = 'outputs/quality_assurance/step24'
AUDIT = 'outputs/failure_analysis/step22/failure_case_audit.jsonl'
PAIRS = 'outputs/oracle_evaluation/oracle_paired_comparison.csv'
MODES = ('retrieved', 'oracle')
EXAMPLES = (
    'What does pathlib.Path.read_text() do in Python 3.14?',
    'What does pathlib.Path.read_text() do in Python 3.14, and how many times did our internal application call it yesterday?',
    'What was our internal deployment budget last quarter?',
    'How did the default multiprocessing start method on Linux change between Python 3.11 and Python 3.14?',
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def local_path(root, name):
    root = Path(root).resolve()
    p = (root / name).resolve()
    require(not Path(name).is_absolute() and p.is_relative_to(root), 'Unsafe artifact path.')
    return p


def verified_bytes(root, name, digest):
    p = local_path(root, name)
    data = p.read_bytes()
    require(hashlib.sha256(data).hexdigest() == digest, 'Checksum mismatch: ' + name)
    return data


def read_json(root, name):
    return json.loads(local_path(root, name).read_text(encoding='utf-8-sig'))


def qa_anchor(root):
    latest = read_json(root, QA + '/latest_run.json')
    run = latest['run']
    require(isinstance(run, str) and run.startswith('qa-') and Path(run).name == run, 'Invalid QA run directory.')
    base = QA + '/' + run
    manifest = json.loads(verified_bytes(root, base+'/qa_manifest.json', latest['manifest_sha256']))
    hashes = manifest['output_hashes']
    report = json.loads(verified_bytes(root, base+'/qa_report.json', hashes['qa_report.json']))
    require(report['status'] == manifest['status'] == 'PASS', 'Latest QA did not pass. Complete Step 24 first.')
    counts = report['test_counts']
    require(counts['total'] >= 148 and counts['passed'] == counts['total'] and not any(counts[k] for k in ('failed','errors','skipped')) and report['pytest_exit_code']==0, 'QA test acceptance failed.')
    require(len(report['checks'])==6 and all(x['status']=='PASS' for x in report['checks']), 'QA acceptance checks incomplete.')
    snapshot = json.loads(verified_bytes(root, base+'/frozen_snapshot.json', hashes['frozen_snapshot.json']))
    require(len(snapshot)==report['frozen_file_count'], 'QA snapshot count mismatch.')
    return report, snapshot


def read_anchored(root, snapshot, name):
    require(name in snapshot, 'Artifact absent from passed QA snapshot: '+name)
    return verified_bytes(root,name,snapshot[name])


def load_dashboard(root):
    """No model imports or inference. Verify only artifacts displayed/used by this app."""
    report, snapshot = qa_anchor(root)
    manifest = json.loads(read_anchored(root,snapshot,VIS+'/visualisation_manifest.json'))
    require(manifest['questions']==60 and manifest['development_questions']==12 and manifest['figures']==11, 'Unexpected report provenance.')
    def read(name):
        digest = manifest['output_hashes'].get(name.removeprefix(VIS+'/')) if name.startswith(VIS+'/') else manifest['input_hashes'].get(name)
        require(digest is not None and snapshot.get(name)==digest, 'Manifest / QA mismatch: '+name)
        return read_anchored(root,snapshot,name)
    def table(name):
        return pd.read_csv(io.BytesIO(read(name)),encoding='utf-8-sig')
    summary=table(VIS+'/report_generation_summary.csv')
    failures=table(VIS+'/report_failure_summary.csv')
    pairs=table(PAIRS)
    diagnoses=table(VIS+'/report_paired_diagnosis.csv')
    index=table(VIS+'/figure_index.csv')
    audit=[json.loads(line) for line in read(AUDIT).decode('utf-8-sig').splitlines() if line.strip()]
    require(len(pairs)==60 and pairs.question_id.is_unique and pairs.category.value_counts().to_dict()=={c:15 for c in CATEGORIES}, 'Invalid paired records.')
    require(len(audit)==60 and {a['question_id']:a['category'] for a in audit}==dict(zip(pairs.question_id,pairs.category)), 'Case audit mismatch.')
    require(len(diagnoses)==60 and diagnoses.question_id.is_unique and set(diagnoses.question_id)==set(pairs.question_id), 'Diagnosis mismatch.')
    require(len(summary)==10 and set(zip(summary.category,summary.context_mode))=={(c,m) for c in ('overall',*CATEGORIES) for m in MODES}, 'Summary mismatch.')
    require(len(failures)==130 and not failures.duplicated(['category','context_mode','indicator']).any(), 'Failure summary mismatch.')
    require(len(index)==11 and index.figure.is_unique and set(index.figure.str.split('_').str[0])=={str(i) for i in range(52,63)}, 'Figure index mismatch.')
    return dict(qa=report,snapshot=snapshot,manifest=manifest,summary=summary,failures=failures,pairs=pairs,diagnoses=diagnoses,index=index,audit={a['question_id']:a for a in audit})


def saved_record(root, data, category, mode, qid):
    require(category in CATEGORIES and mode in MODES, 'Unknown saved experiment.')
    run=('test-' if mode=='retrieved' else 'oracle-')+category.replace('_','-')
    name=f'outputs/rag_runs/{run}/responses.jsonl'
    require(data['manifest']['input_hashes'].get(name)==data['snapshot'].get(name) and name in data['snapshot'], 'Unverified response records.')
    rows=[json.loads(line) for line in read_anchored(root,data['snapshot'],name).decode('utf-8-sig').splitlines() if line.strip()]
    require(len(rows)==15 and len({r['question_id'] for r in rows})==15, 'Invalid saved run size.')
    matches=[r for r in rows if r['question_id']==qid and r['category']==category]
    require(len(matches)==1 and matches[0]['question']==data['audit'][qid]['question'], 'Saved question mismatch.')
    return matches[0]


def figure_bytes(root,data,row):
    name=VIS+'/'+row['png']
    require(row['png']==row['figure']+'.png' and data['manifest']['output_hashes'].get(row['png'])==data['snapshot'].get(name) and name in data['snapshot'], 'Invalid figure reference.')
    return read_anchored(root,data['snapshot'],name)


def format_rate(value):
    return 'N/A' if value is None or pd.isna(value) else f'{float(value):.2%}'


def validate_question(question):
    require(isinstance(question,str) and bool(question.strip()) and len(question.strip())<=1000, 'Enter a question containing 1–1000 characters.')
    return question.strip()


def verify_runtime(root):
    """Verify frozen runtime code/config before inference; no test reference data is parsed."""
    _, snapshot=qa_anchor(root)
    frozen=json.loads(read_anchored(root,snapshot,'config/heldout_protocol.json'))
    require(frozen['prompt_version']=='rag-grounded-v2','Unexpected prompt version.')
    for name,digest in frozen['input_hashes'].items():
        # Runtime uses only code/config; the saved QA dashboard separately verifies its evaluation inputs.
        if name.startswith(('src/','scripts/','config/')):
            require(snapshot.get(name)==digest,'Runtime hash mismatch: '+name)
            read_anchored(root,snapshot,name)
    return frozen


def run_query(root,question,*,live=False,confirmed=False, pipeline_factory=None,client_factory=None):
    question=validate_question(question)
    require(not live or confirmed,'Confirm live Gemini generation first.')
    root=Path(root).resolve()
    frozen=verify_runtime(root)
    # Prevent model-hub downloads during demo; semantic model must already be cached.
    os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
    if pipeline_factory is None:
        from src.generation.rag_pipeline import RAGPipeline
        pipeline_factory=lambda r:RAGPipeline.load(r,live=False)
    pipeline=pipeline_factory(root)
    try:
        if live:
            if client_factory is None:
                from src.generation.gemini_client import GeminiClient,GeminiSettings
                settings=GeminiSettings.from_project(root)
                require(asdict(settings)==frozen['generation_settings'],'Generation settings differ from frozen experiment.')
                pipeline.client=GeminiClient(settings,root/'outputs/demo/step25/gemini_api_attempts.jsonl')
            else:
                pipeline.client=client_factory(root,frozen)
        return pipeline.answer(question,label='interactive_demo')
    finally:
        pipeline.close()
