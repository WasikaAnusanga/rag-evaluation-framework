"""Step 25 tests: no Streamlit server, network, or real Gemini requests."""
import hashlib
import json
from pathlib import Path
import pandas as pd
import pytest
from scripts import demo_support as d


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def write(root, name, obj):
    p=root/name;p.parent.mkdir(parents=True,exist_ok=True)
    if isinstance(obj, bytes): p.write_bytes(obj)
    else: p.write_text(json.dumps(obj),encoding='utf-8')
    return p


def csv(root,name,rows):
    p=root/name;p.parent.mkdir(parents=True,exist_ok=True);pd.DataFrame(rows).to_csv(p,index=False);return p


@pytest.fixture
def project(tmp_path):
    root=tmp_path; pairs=[]; audit=[]; summaries=[]; failures=[]; diagnoses=[]; figures=[]; inputs={}; outputs={}
    for cat in d.CATEGORIES:
        for i in range(15):
            qid=f'{cat}-{i}'; pairs.append(dict(question_id=qid,category=cat));audit.append(dict(question_id=qid,category=cat,question=f'Question {qid}',reference_answer='REFERENCE_NOT_FOR_INFERENCE'))
            diagnoses.append(dict(question_id=qid,category=cat))
        for mode in d.MODES:
            run=('test-' if mode=='retrieved' else 'oracle-')+cat.replace('_','-')
            name=f'outputs/rag_runs/{run}/responses.jsonl'
            records=[dict(question_id=f'{cat}-{i}',category=cat,question=f'Question {cat}-{i}',outcome='success') for i in range(15)]
            inputs[name]=sha(write(root,name,('\n'.join(map(json.dumps,records))+'\n').encode()))
    for cat in ('overall',*d.CATEGORIES):
        for mode in d.MODES:
            summaries.append(dict(category=cat,context_mode=mode,end_to_end_correctness=1))
            failures.extend(dict(category=cat,context_mode=mode,indicator=str(i),rate=0) for i in range(13))
    for name, rows in [(d.PAIRS,pairs),(d.VIS+'/report_generation_summary.csv',summaries),(d.VIS+'/report_failure_summary.csv',failures),(d.VIS+'/report_paired_diagnosis.csv',diagnoses)]:
        digest=sha(csv(root,name,rows))
        if name.startswith(d.VIS+'/'): outputs[name.removeprefix(d.VIS+'/')]=digest
        else: inputs[name]=digest
    inputs[d.AUDIT]=sha(write(root,d.AUDIT,('\n'.join(map(json.dumps,audit))+'\n').encode()))
    for n in range(52,63):
        stem=f'{n}_figure';name=stem+'.png';outputs[name]=sha(write(root,d.VIS+'/'+name,b'test PNG bytes'))
        figures.append(dict(figure=stem,png=name,split='development' if n<54 else 'held-out'))
    outputs['figure_index.csv']=sha(csv(root,d.VIS+'/figure_index.csv',figures))
    freeze={'prompt_version':'rag-grounded-v2','generation_settings':{},'input_hashes':{}}
    inputs['config/heldout_protocol.json']=sha(write(root,'config/heldout_protocol.json',freeze))
    vis={'questions':60,'development_questions':12,'figures':11,'input_hashes':inputs,'output_hashes':outputs}
    snapshot={**inputs,**{d.VIS+'/'+k:v for k,v in outputs.items()}}
    snapshot[d.VIS+'/visualisation_manifest.json']=sha(write(root,d.VIS+'/visualisation_manifest.json',vis))
    base=d.QA+'/qa-test';report=dict(status='PASS',test_counts=dict(total=148,passed=148,failed=0,errors=0,skipped=0),pytest_exit_code=0,checks=[dict(status='PASS')]*6,frozen_file_count=len(snapshot))
    hashes={'qa_report.json':sha(write(root,base+'/qa_report.json',report)),'frozen_snapshot.json':sha(write(root,base+'/frozen_snapshot.json',snapshot))}
    m=write(root,base+'/qa_manifest.json',dict(status='PASS',output_hashes=hashes))
    write(root,d.QA+'/latest_run.json',dict(run='qa-test',manifest_sha256=sha(m)))
    return root


def test_dashboard_reads_balanced_saved_results(project):
    data=d.load_dashboard(project)
    assert len(data['pairs'])==60 and len(data['audit'])==60 and len(data['index'])==11
    assert d.format_rate(None)=='N/A' and d.format_rate(float('nan'))=='N/A' and d.format_rate(.5)=='50.00%'


def test_modified_table_rejected(project):
    p=project/d.VIS/'report_generation_summary.csv';p.write_text('changed')
    with pytest.raises(ValueError,match='Checksum mismatch'):d.load_dashboard(project)


def test_failed_qa_rejected(project):
    base=d.QA+'/qa-test';p=project/base/'qa_report.json';report=json.loads(p.read_text());report['status']='FAIL';write(project,base+'/qa_report.json',report)
    m=project/base/'qa_manifest.json';manifest=json.loads(m.read_text());manifest['status']='FAIL';manifest['output_hashes']['qa_report.json']=sha(p);write(project,base+'/qa_manifest.json',manifest)
    write(project,d.QA+'/latest_run.json',dict(run='qa-test',manifest_sha256=sha(m)))
    with pytest.raises(ValueError,match='QA did not pass'):d.load_dashboard(project)


def test_unsafe_path_rejected(project):
    with pytest.raises(ValueError,match='Unsafe'):d.local_path(project,'../outside')


def test_saved_record_and_figure_checks(project):
    data=d.load_dashboard(project);cat=d.CATEGORIES[0]
    assert d.saved_record(project,data,cat,'oracle',cat+'-0')['question_id']==cat+'-0'
    row=data['index'].iloc[0].to_dict();assert d.figure_bytes(project,data,row)==b'test PNG bytes'
    (project/d.VIS/row['png']).write_bytes(b'changed')
    with pytest.raises(ValueError,match='Checksum mismatch'):d.figure_bytes(project,data,row)


def test_question_validation_and_live_consent(project):
    for question in ('','   ','a'*1001):
        with pytest.raises(ValueError,match='1–1000'):d.validate_question(question)
    with pytest.raises(ValueError,match='Confirm'):d.run_query(project,'Question',live=True,pipeline_factory=lambda _:pytest.fail('Must not start pipeline'))


class FakePipeline:
    def __init__(self):self.client=None;self.closed=False;self.calls=[]
    def answer(self,question,label):
        self.calls.append((question,label));return dict(outcome='success' if self.client else 'preview',question=question)
    def close(self):self.closed=True


def test_preview_uses_no_client_and_no_reference_labels(project,monkeypatch):
    monkeypatch.setenv('HF_HUB_OFFLINE','1');monkeypatch.setenv('TRANSFORMERS_OFFLINE','1')
    p=FakePipeline()
    record=d.run_query(project,'  A new question  ',pipeline_factory=lambda _:p,client_factory=lambda *_:pytest.fail('No client in preview'))
    assert record['outcome']=='preview' and p.closed and p.client is None and p.calls==[('A new question','interactive_demo')]


def test_confirmed_live_and_cleanup_on_failure(project,monkeypatch):
    monkeypatch.setenv('HF_HUB_OFFLINE','1');monkeypatch.setenv('TRANSFORMERS_OFFLINE','1')
    p=FakePipeline();client=object()
    result=d.run_query(project,'New question',live=True,confirmed=True,pipeline_factory=lambda _:p,client_factory=lambda *_:client)
    assert result['outcome']=='success' and p.client is client and p.closed
    p=FakePipeline()
    def fail(*_):raise RuntimeError('Synthetic client failure')
    with pytest.raises(RuntimeError,match='Synthetic'):d.run_query(project,'Question',live=True,confirmed=True,pipeline_factory=lambda _:p,client_factory=fail)
    assert p.closed
