"""Offline pipeline tests using deterministic test doubles; no API calls."""
import json
from types import SimpleNamespace
from pathlib import Path
import pytest
from src.generation.rag_pipeline import RAGPipeline
from src.generation.rag_prompt import RAGAnswer
from src.generation.gemini_client import GenerationError, GenerationResult
from scripts.run_rag import load_development, run_development, save_checkpoint
from src.retrieval.retrieval_optimizer import sha256, CATEGORIES


def chunk(i=1):
    return dict(chunk_id=f'c{i}',document_id='d1',text='Atlas starts at 09:30.',
                python_version='3.14',module='atlas',section_title='Start',rank=i,
                score=.9, citation_urls=['https://example.org/atlas'],
                block_spans=[dict(block_id='b1',word_start=0,word_end=4)])


class Retriever:
    config={'method':'tfidf','top_k':3}
    def __init__(self,hits=None): self.hits=[chunk()] if hits is None else hits;self.calls=[]
    def search(self,q): self.calls.append(q);return self.hits


class Client:
    def __init__(self,response=None,error=None): self.response=response;self.error=error;self.calls=[];self.closed=False
    def generate(self,prompt,schema,*,system_instruction,label):
        self.calls.append((json.loads(prompt),schema,system_instruction,label))
        if self.error: raise self.error
        answer=self.response or RAGAnswer(answer='Atlas starts at 09:30.',status='answered',citations=['S1'],missing_information=[])
        return GenerationResult('test-id','gemini-3.1-flash-lite',None,answer,{'total_token_count':42},1,5.0,'STOP')
    def close(self): self.closed=True


def development_root(tmp_path):
    corpus=tmp_path/'data/processed/document_chunks.jsonl';corpus.parent.mkdir(parents=True);corpus.write_text('{}\n')
    data=tmp_path/'data/evaluation';data.mkdir();path=data/'development_questions.jsonl'
    questions=[]
    for cat in CATEGORIES:
        for i in range(3):
            has=cat!='unanswerable'
            questions.append(dict(question_id=f'{cat}_{i}',split='dev',label_status='reviewed',category=cat,
                question=f'Question {cat} {i}',reference_answer='SECRET_REFERENCE',has_answer=has,
                relevant_chunk_ids=['c1'] if has else [],relevant_document_ids=['d1'] if has else [],
                evidence_groups=[dict(group_id='g1',alternatives=[dict(block_id='b1',word_start=0,word_end=4)])] if has else []))
    path.write_text(''.join(json.dumps(q)+'\n' for q in questions))
    (data/'evaluation_manifest.json').write_text(json.dumps(dict(status='reviewed',output_hashes={path.name:sha256(path)},fingerprints={corpus.name:sha256(corpus)})))
    return tmp_path


def test_preview_never_calls_api():
    r=RAGPipeline(Retriever()).answer('When?')
    assert r['outcome']=='preview' and r['response'] is None and r['validated_answer'] is None
    assert r['source_count']==1 and r['prompt_sha256']


def test_valid_response_and_metadata():
    client=Client();p=RAGPipeline(Retriever(),client);r=p.answer('When?');p.close()
    assert r['outcome']=='success' and r['contract_pass'] and r['resolved_citations'][0]['chunk_id']=='c1'
    assert r['generation']['usage']['total_token_count']==42 and client.closed
    payload=client.calls[0][0];assert set(payload)=={'question','sources'} and 'score' not in payload['sources'][0]


def test_invalid_citation_is_not_validated():
    c=Client(RAGAnswer(answer='A',status='answered',citations=['S99'],missing_information=[]))
    r=RAGPipeline(Retriever(),c).answer('When?')
    assert r['outcome']=='contract_failure' and r['validated_answer'] is None and r['response']['citations']==['S99']


def test_api_error_is_distinct():
    c=Client(error=GenerationError('api_error','id',429,'quota'))
    r=RAGPipeline(Retriever(),c).answer('When?')
    assert r['outcome']=='api_error' and r['response'] is None and r['contract_pass'] is None
    assert r['generation']['http_status']==429


def test_invalid_response_is_distinct():
    r=RAGPipeline(Retriever(),Client(error=GenerationError('invalid_response','id',200))).answer('When?')
    assert r['outcome']=='invalid_response' and r['validated_answer'] is None


def test_empty_context_is_sent_and_validated():
    c=Client(RAGAnswer(answer='Not available.',status='insufficient_information',citations=[],missing_information=['Time']))
    r=RAGPipeline(Retriever([]),c).answer('When?')
    assert r['outcome']=='success' and c.calls[0][0]['sources']==[]


def test_frozen_budget_and_invalid_input():
    p=RAGPipeline(Retriever([chunk(i) for i in range(1,5)]))
    with pytest.raises(ValueError,match='Top-K'):p.answer('When?')
    with pytest.raises(ValueError,match='non-empty'):p.answer(' ')


def test_provided_context_does_not_retrieve():
    retriever=Retriever();r=RAGPipeline(retriever,Client()).answer_with_context('When?',[chunk()])
    assert r['context_mode']=='provided' and not retriever.calls and r['retrieval_ms'] is None


def test_development_preview_and_leakage(tmp_path):
    root=development_root(tmp_path);p=RAGPipeline(Retriever());dest=root/'run';base={'mode':'preview'}
    assert run_development(root,p,dest,base)==0
    records=[json.loads(x) for x in (dest/'responses.jsonl').read_text().splitlines()]
    assert len(records)==12 and all('SECRET_REFERENCE' not in r['prompt'] for r in records)
    assert all('category' not in json.loads(r['prompt']) for r in records)
    assert json.loads((dest/'manifest.json').read_text())['completed']
    with pytest.raises(ValueError,match='already exists'):run_development(root,p,dest,base)
    assert len(p.retriever.calls)==12


def test_resume_retains_failure_and_rejects_changes(tmp_path):
    root=development_root(tmp_path);dest=root/'run';base={'mode':'live'}
    p=RAGPipeline(Retriever(),Client(error=GenerationError('api_error','id',429)))
    assert run_development(root,p,dest,base)==1
    first=(dest/'responses.jsonl').read_text().splitlines()[0]
    with pytest.raises(ValueError,match='configuration changed'):run_development(root,p,dest,{'mode':'preview'},resume=True)
    p=RAGPipeline(Retriever(),Client())
    assert run_development(root,p,dest,base,resume=True)==1
    assert len(p.retriever.calls)==11 and (dest/'responses.jsonl').read_text().splitlines()[0]==first
    assert json.loads((dest/'manifest.json').read_text())['completed']
    (dest/'responses.jsonl').write_text('tampered')
    with pytest.raises(ValueError,match='checksum'):run_development(root,p,dest,base,resume=True)
