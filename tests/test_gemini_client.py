import json
from types import SimpleNamespace as NS
import pytest
from src.generation.gemini_client import GeminiClient, GeminiSettings, GenerationError, SmokeAnswer

class ApiError(Exception):
    def __init__(self, code):
        self.code=code
        super().__init__('PRIVATE_KEY_SHOULD_NOT_BE_LOGGED')

class Fake:
    def __init__(self, *items):
        self.items=list(items); self.calls=[]; self.models=self
    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        item=self.items.pop(0)
        if isinstance(item, Exception): raise item
        return item

def response(text=None, reason='STOP', usage=True):
    return NS(text=text if text is not None else '{"answer":"09:30","status":"answered","citations":["S1"]}',
              candidates=[NS(finish_reason=NS(value=reason))], model_version='test-model',response_id='test-id',
              usage_metadata=NS(prompt_token_count=10,candidates_token_count=5,total_token_count=17,thoughts_token_count=2) if usage else None)

def setup(tmp_path,*items,retries=3):
    fake=Fake(*items); delays=[]
    client=GeminiClient(GeminiSettings(max_retries=retries),tmp_path/'log.jsonl',client=fake,sleep=delays.append)
    return client,fake,delays

def logs(client): return [json.loads(x) for x in client.log_path.read_text().splitlines()]

def test_structured_success(tmp_path):
    c,f,_=setup(tmp_path,response()); r=c.generate('question',SmokeAnswer,system_instruction='system')
    assert r.data.answer=='09:30' and r.attempts==1 and r.finish_reason=='STOP'
    assert f.calls[0]['config']['response_json_schema']['properties']['status']['enum'] == ['answered', 'insufficient_information']
    assert 'response_schema' not in f.calls[0]['config']
    assert 'candidate_count' not in f.calls[0]['config']
    assert 'minLength' not in f.calls[0]['config']['response_json_schema']['properties']['answer']
    assert f.calls[0]['config']['response_json_schema']['additionalProperties'] is False
    assert f.calls[0]['config']['system_instruction']=='system'
    assert logs(c)[0]['status']=='success'

def test_usage_tracking(tmp_path):
    c,_,_=setup(tmp_path,response()); r=c.generate('x',SmokeAnswer)
    assert r.usage['total_token_count']==17 and r.usage['thoughts_token_count']==2
    assert logs(c)[0]['usage']==r.usage

def test_missing_usage(tmp_path):
    c,_,_=setup(tmp_path,response(usage=False)); assert all(x is None for x in c.generate('x',SmokeAnswer).usage.values())

def test_retry_transient(tmp_path):
    c,f,d=setup(tmp_path,ApiError(429),ApiError(503),response()); r=c.generate('x',SmokeAnswer)
    assert r.attempts==3 and d==[2,4] and len(f.calls)==3
    assert len({x['request_id'] for x in logs(c)})==1

def test_no_retry_permanent_and_safe_logging(tmp_path):
    c,f,d=setup(tmp_path,ApiError(403))
    with pytest.raises(GenerationError) as exc: c.generate('PRIVATE_PROMPT',SmokeAnswer)
    assert exc.value.status_code==403 and len(f.calls)==1 and not d
    assert 'PRIVATE' not in c.log_path.read_text() and 'PRIVATE' not in str(exc.value)

def test_retry_limit(tmp_path):
    c,f,d=setup(tmp_path,ApiError(503),ApiError(503),retries=1)
    with pytest.raises(GenerationError): c.generate('x',SmokeAnswer)
    assert len(f.calls)==2 and len(d)==1 and not logs(c)[-1]['will_retry']

def test_invalid_json_no_retry(tmp_path):
    c,f,d=setup(tmp_path,response('not JSON'))
    with pytest.raises(GenerationError,match='invalid_response'): c.generate('x',SmokeAnswer)
    assert len(f.calls)==1 and not d and logs(c)[0]['usage']['total_token_count']==17

def test_schema_validation(tmp_path):
    c,_,_=setup(tmp_path,response('{"answer":"yes","status":"unknown","citations":[]}'))
    with pytest.raises(GenerationError,match='invalid_response'): c.generate('x',SmokeAnswer)

def test_non_stop_finish(tmp_path):
    c,_,_=setup(tmp_path,response(reason='MAX_TOKENS'))
    with pytest.raises(GenerationError,match='invalid_response'): c.generate('x',SmokeAnswer)
    assert logs(c)[0]['finish_reason']=='MAX_TOKENS'

def test_invalid_inputs(tmp_path):
    c,f,_=setup(tmp_path)
    with pytest.raises(ValueError): c.generate(' ',SmokeAnswer)
    with pytest.raises(TypeError): c.generate('x',dict)
    with pytest.raises(ValueError): GeminiSettings(max_retries=-1)
    assert not f.calls


def test_bad_request_safe_diagnostic(tmp_path):
    error=ApiError(400)
    error.args=('candidateCount rejected PRIVATE_KEY_SHOULD_NOT_BE_LOGGED',)
    c,f,d=setup(tmp_path,error)
    with pytest.raises(GenerationError) as exc:
        c.generate('PRIVATE_PROMPT',SmokeAnswer)
    assert exc.value.hint=='candidate_count_rejected'
    assert logs(c)[0]['diagnostic']=='candidate_count_rejected'
    assert 'PRIVATE' not in c.log_path.read_text() and 'PRIVATE' not in str(exc.value)
    assert len(f.calls)==1 and not d


def test_local_constraints_preserved(tmp_path):
    for invalid in ('{"answer":"","status":"answered","citations":[]}',
                    '{"answer":"yes","status":"answered","citations":[],"extra":1}'):
        c,f,d=setup(tmp_path,response(invalid))
        with pytest.raises(GenerationError,match='invalid_response'):
            c.generate('x',SmokeAnswer)
        assert len(f.calls)==1 and not d
