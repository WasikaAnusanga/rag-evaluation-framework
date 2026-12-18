"""Offline tests for oracle selection, trace validation and paired evaluation."""
import json
from types import SimpleNamespace
import pytest
from scripts import evaluate_oracle as o, evaluate_generation as ev
from src.generation.rag_pipeline import RAGPipeline
from src.generation.rag_prompt import RAGAnswer
from src.generation.gemini_client import GenerationResult, GenerationError

CONFIG={'method':'tfidf','top_k':1}
def chunk(cid,a,b,version='3.14',block='b1',doc='d1'):
    return dict(chunk_id=cid,document_id=doc,python_version=version,module='atlas',section_title='Start',source_url='https://example.org/atlas',citation_urls=['https://example.org/atlas'],text='Atlas starts at 09:30.',block_spans=[dict(block_id=block,word_start=a,word_end=b)])
def alt(ids,a=0,b=4,version='3.14',block='b1',doc='d1'):
    return dict(block_id=block,document_id=doc,python_version=version,word_start=a,word_end=b,supporting_chunk_ids=ids,text='PRIVATE_ANNOTATION',citation_url='https://example.org/atlas')
def question(groups=None,category='fully_answerable',qid='TF01'):
    if groups is None: groups=[dict(group_id='g1',claim='PRIVATE_CLAIM',alternatives=[alt(['c1','c2'])])]
    return dict(question_id=qid,question='When does Atlas start?',category=category,split='test',has_answer=bool(groups),reference_answer='PRIVATE_REFERENCE',evidence_groups=groups)
def corpus(): return {c['chunk_id']:c for c in [chunk('c1',0,2),chunk('c2',2,4)]}
class Client:
    def __init__(self): self.calls=[];self.fail=False
    def generate(self,prompt,schema,*,system_instruction,label):
        self.calls.append(json.loads(prompt))
        if self.fail: raise GenerationError('api_error','id',429,'quota')
        answer=RAGAnswer(answer='Atlas starts at 09:30.',status='answered',citations=['S1'],missing_information=[])
        return GenerationResult('id','gemini-3.1-flash-lite',None,answer,{},1,5.,'STOP')
def make_pipeline(client):return RAGPipeline(SimpleNamespace(config=CONFIG),client)

def test_joint_coverage_and_no_top_k_cap():
    q=question();hits=o.select_context(q,corpus());assert [c['chunk_id'] for c in hits]==['c1','c2'];assert o.coverage(q,hits)['complete_evidence_at_k']==1
    assert len(hits)>CONFIG['top_k']

def test_alternative_and_determinism():
    c=corpus();c['c3']=chunk('c3',0,4);q=question([dict(group_id='g1',claim='x',alternatives=[alt(['c2','c1']),alt(['c3'])])])
    assert [x['chunk_id'] for x in o.select_context(q,c)]==['c3']

def test_empty_control_and_invalid_labels():
    q=question([],category='unanswerable');assert o.select_context(q,corpus())==[];assert o.coverage(q,[])==dict(evidence_coverage_at_k=None,complete_evidence_at_k=None)
    with pytest.raises(ValueError):o.select_context(question([],category='fully_answerable'),corpus())

def test_incomplete_and_wrong_version():
    q=question([dict(group_id='g1',claim='x',alternatives=[alt(['c1'])])]);
    with pytest.raises(ValueError,match='no complete'):o.select_context(q,corpus())
    c=corpus();c['c1']['python_version']='3.11'
    with pytest.raises(ValueError,match='version'):o.select_context(question(),c)

def test_protocol_immutable(tmp_path):
    d={'policy':'x'};x=o.freeze(tmp_path,d);assert o.freeze(tmp_path,d)==x
    with pytest.raises(ValueError,match='changed'):o.freeze(tmp_path,{'policy':'y'})

def test_live_trace_and_label_isolation(tmp_path):
    q=question();plans={q['question_id']:o.select_context(q,corpus())};base={'prompt_version':'rag-grounded-v2'};client=Client();pipeline=make_pipeline(client)
    assert o.run(tmp_path,q['category'],[q],plans,base,pipeline)
    assert len(client.calls)==1 and set(client.calls[0])=={'question','sources'} and 'PRIVATE_' not in json.dumps(client.calls[0])
    records,_=o.h.checkpoint_records(o.run_dir(tmp_path,q['category']),base,[q]);o.validate_records([q],records,plans,base,CONFIG)
    records[0]['prompt']='tampered'
    with pytest.raises(ValueError,match='trace'):o.validate_records([q],records,plans,base,CONFIG)

def test_resume_preserves_failure(tmp_path):
    qs=[question(qid='TF01'),question(qid='TF02')];plans={q['question_id']:o.select_context(q,corpus()) for q in qs};base={'prompt_version':'rag-grounded-v2'};c=Client();c.fail=True;p=make_pipeline(c)
    assert not o.run(tmp_path,'fully_answerable',qs,plans,base,p);old=ev.read_jsonl(o.run_dir(tmp_path,'fully_answerable')/'responses.jsonl')[0]
    c.fail=False;assert o.run(tmp_path,'fully_answerable',qs,plans,base,p,resume=True)
    records,_=o.h.checkpoint_records(o.run_dir(tmp_path,'fully_answerable'),base,qs);assert records[0]==old and len(c.calls)==2

def test_review_pair_and_metadata(tmp_path):
    q=question();hits=o.select_context(q,corpus());p=make_pipeline(Client());r=p.answer_with_context(q['question'],hits,context_mode='oracle');r.update(question_id=q['question_id'],category=q['category'],retrieval_metrics=o.coverage(q,hits))
    reviews=[{k:str(v) for k,v in ev.review_rows([q],[r])[0].items()}]
    with pytest.raises(ValueError):o.validate_reviews([q],[r],reviews)
    reviews[0].update(relevant_source_ids='S1;S2',claim_judgments='supported | Atlas starts at 09:30 | S1',correctness_score='1',review_notes='Synthetic evidence',reviewed='1')
    rows,_=o.validate_reviews([q],[r],reviews);b=dict(rows[0],end_to_end_correctness=.5);pair=o.paired_row(q,r,b,r,rows[0]);assert pair['correctness_delta']==.5
    reviews[0]['record_id']='wrong'
    with pytest.raises(ValueError,match='metadata'):o.validate_reviews([q],[r],reviews)
