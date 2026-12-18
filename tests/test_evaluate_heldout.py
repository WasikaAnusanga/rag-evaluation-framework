"""Offline checks for held-out governance, checkpoints and Step 16 metric reuse."""
import json
from pathlib import Path
from types import SimpleNamespace
import pytest
from scripts import evaluate_heldout as h
from scripts import evaluate_generation as ev
from src.generation.rag_pipeline import RAGPipeline
from src.generation.rag_prompt import RAGAnswer
from src.generation.gemini_client import GenerationResult, GenerationError

CAT='fully_answerable'
CONFIG={'method':'tfidf','top_k':3}
CHUNK=dict(chunk_id='c1',document_id='d1',text='Atlas starts at 09:30.',python_version='3.14',module='atlas',section_title='Start',source_url='https://example.org/atlas',citation_urls=['https://example.org/atlas'],block_spans=[dict(block_id='b1',word_start=0,word_end=4)])

class Retriever:
    config=CONFIG
    def search(self,q): return [dict(CHUNK,rank=1,score=.9)]

class Client:
    def __init__(self,fail=False): self.calls=[];self.fail=fail
    def generate(self,prompt,schema,*,system_instruction,label):
        self.calls.append(json.loads(prompt))
        if self.fail: raise GenerationError('api_error','test-id',429,'quota')
        answer=RAGAnswer(answer='Atlas starts at 09:30.',status='answered',citations=['S1'],missing_information=[])
        return GenerationResult('test-id','gemini-3.1-flash-lite',None,answer,{'total_token_count':42},1,5.,'STOP')


def put(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(obj),encoding='utf-8')

@pytest.fixture
def setup(tmp_path,monkeypatch):
    root=tmp_path
    # Synthetic fixture, no actual test labels or API credentials.
    corpus=root/h.CORPUS;corpus.parent.mkdir(parents=True);corpus.write_text(json.dumps(CHUNK)+'\n',encoding='utf-8')
    labels=root/h.LABELS;labels.parent.mkdir(parents=True)
    qs=[]
    for cat in h.CATEGORIES:
        for i in range(15):
            has=cat!='unanswerable';qs.append(dict(question_id=f'{cat}-{i}',question=f'When? {i}',category=cat,split='test',label_status='reviewed',reference_answer='SECRET_REFERENCE',has_answer=has,relevant_chunk_ids=['c1'] if has else [],relevant_document_ids=['d1'] if has else [],evidence_groups=[dict(group_id='g',claim='time',alternatives=[dict(block_id='b1',word_start=0,word_end=4,text=CHUNK['text'],citation_url=CHUNK['source_url'])])] if has else []))
    labels.write_text(''.join(json.dumps(q)+'\n' for q in qs),encoding='utf-8')
    put(labels.parent/'evaluation_manifest.json',dict(status='reviewed',test_questions=60,fingerprints={corpus.name:ev.sha(corpus)},output_hashes={labels.name:ev.sha(labels)}))
    put(root/'config/retrieval_config.json',{'selected_configuration':CONFIG})
    for p in ['src/evaluation/generation_metrics.py','scripts/evaluate_generation.py','scripts/evaluate_heldout.py']:
        put(root/p,{'fixture':p})
    current=dict(prompt_version='rag-grounded-v2',generation_settings={'model':'gemini-3.1-flash-lite'},input_hashes={'config/retrieval_config.json':ev.sha(root/'config/retrieval_config.json')})
    monkeypatch.setattr(h,'fingerprint',lambda *a:current)
    dev=root/'outputs/rag_runs/dev-live/manifest.json';put(dev,dict(current,completed=True,recorded_questions=12,evaluation_split='dev',final_test_loaded=False,mode='live'))
    put(root/'outputs/generation_evaluation/dev-live/generation_metrics_manifest.json',dict(split='dev',questions=12,final_test_loaded=False,run_id='dev-live',output_hashes={},input_hashes={dev.relative_to(root).as_posix():ev.sha(dev)}))
    frozen=h.protocol(root);selected=h.load_category(root,CAT,frozen);base=h.base_manifest(root,CAT,frozen)
    return root,selected,base


def test_category_isolation(setup):
    root,qs,base=setup
    assert len(qs)==15 and all(q['category']==CAT and q['split']=='test' for q in qs)
    assert base['test_dataset_records_loaded']==60 and base['selected_category_questions']==15


def test_protocol_freeze(setup):
    root,_,_=setup;assert h.protocol(root)==ev.read_json(root/h.FREEZE)
    (root/'scripts/evaluate_heldout.py').write_text('changed')
    with pytest.raises(ValueError,match='protocol changed'):h.protocol(root)


def test_labels_tampering(setup):
    root,_,_=setup;frozen=h.protocol(root)
    with (root/h.LABELS).open('a') as f:f.write('\n')
    with pytest.raises(ValueError,match='checksum'):h.load_category(root,CAT,frozen)


def test_live_run_and_leakage(setup):
    root,qs,base=setup;c=Client();assert h.run_category(root,CAT,RAGPipeline(Retriever(),c),qs,base)
    assert len(c.calls)==15 and all(set(x)=={'question','sources'} and 'SECRET_REFERENCE' not in json.dumps(x) for x in c.calls)
    with pytest.raises(ValueError,match='Run exists'):h.run_category(root,CAT,RAGPipeline(Retriever(),c),qs,base)


def test_resume_preserves_failure(setup):
    root,qs,base=setup;c=Client(True);assert not h.run_category(root,CAT,RAGPipeline(Retriever(),c),qs,base)
    d=root/'outputs/rag_runs'/h.RUN_IDS[CAT];old=ev.read_jsonl(d/'responses.jsonl')[0]
    c.fail=False;assert h.run_category(root,CAT,RAGPipeline(Retriever(),c),qs,base,resume=True)
    records,_=h.checkpoint_records(d,base,qs);assert len(records)==15 and records[0]==old and len(c.calls)==15
    assert h.run_category(root,CAT,RAGPipeline(Retriever(),c),qs,base,resume=True) and len(c.calls)==15


def test_review_and_metrics(setup):
    root,qs,base=setup;h.run_category(root,CAT,RAGPipeline(Retriever(),Client()),qs,base)
    d=h.prepare(root,CAT,qs,base)
    with pytest.raises(ValueError,match='Review incomplete'):h.finalize(root,CAT,qs,base)
    rows=ev.read_csv(d/'generation_review.csv')
    for row in rows:row.update(relevant_source_ids='S1',claim_judgments='supported | Atlas starts at 09:30 | S1',correctness_score='1',review_notes='Synthetic evidence.',reviewed='1')
    ev.write_csv(d/'generation_review.csv',rows);metrics,summary=h.finalize(root,CAT,qs,base)
    assert len(metrics)==15 and summary[0]['faithfulness']==1 and summary[0]['end_to_end_correctness']==1
    rows[0]['record_id']='tampered';ev.write_csv(d/'generation_review.csv',rows)
    with pytest.raises(ValueError,match='metadata changed'):h.finalize(root,CAT,qs,base)
