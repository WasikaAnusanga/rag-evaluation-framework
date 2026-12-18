"""Gemini transport, structured response validation and safe attempt telemetry."""
from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import TypeVar, Literal

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field, ValidationError

T = TypeVar('T', bound=BaseModel)


class SmokeAnswer(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    answer: str = Field(min_length=1)
    status: Literal['answered', 'insufficient_information']
    citations: list[str]


@dataclass(frozen=True)
class GeminiSettings:
    model: str = 'gemini-3.1-flash-lite'
    temperature: float = 0.0
    max_output_tokens: int = 1024
    max_retries: int = 3  # additional attempts after initial request
    timeout_ms: int = 120000

    def __post_init__(self):
        if not self.model or not 0 <= self.temperature <= 2:
            raise ValueError('Invalid model or temperature.')
        if self.max_output_tokens < 1 or self.timeout_ms < 1 or not 0 <= self.max_retries <= 5:
            raise ValueError('Invalid token limit, timeout or retry count.')

    @classmethod
    def from_project(cls, root: Path):
        load_dotenv(root / '.env', override=False)
        raw = yaml.safe_load((root / 'config/settings.yaml').read_text(encoding='utf-8'))['generation']
        model = os.getenv('GEMINI_MODEL') or raw['model']
        if model != raw['model']:
            raise ValueError('GEMINI_MODEL differs from config/settings.yaml. Resolve explicitly before running.')
        return cls(model=model, temperature=float(raw['temperature']),
                   max_output_tokens=int(raw['max_output_tokens']), max_retries=int(raw['max_retries']))


class GenerationError(RuntimeError):
    def __init__(self, kind, request_id, status_code=None, hint=None):
        self.kind, self.request_id, self.status_code = kind, request_id, status_code
        self.hint = hint
        suffix = f'; diagnostic={hint}' if hint else ''
        super().__init__(f'{kind}; request_id={request_id}; HTTP={status_code}{suffix}')


@dataclass
class GenerationResult:
    request_id: str
    model: str
    model_version: str | None
    data: BaseModel
    usage: dict
    attempts: int
    latency_ms: float
    finish_reason: str

    def to_dict(self):
        return {**asdict(self), 'data': self.data.model_dump(mode='json')}


def _get(obj, name, default=None):
    return getattr(obj, name, default) if obj is not None else default


def usage_counts(response):
    usage = _get(response, 'usage_metadata')
    fields = ['prompt_token_count', 'candidates_token_count', 'thoughts_token_count',
              'cached_content_token_count', 'total_token_count']
    return {field: _get(usage, field) for field in fields}


def finish_reason(response):
    candidates = _get(response, 'candidates') or []
    reason = _get(candidates[0], 'finish_reason') if candidates else None
    return str(_get(reason, 'value', reason) or 'UNKNOWN').split('.')[-1]


def error_status(exc):
    code = _get(exc, 'code') or _get(exc, 'status_code') or _get(_get(exc, 'response'), 'status_code')
    try:
        return int(code)
    except (ValueError, TypeError):
        return None



def api_error_hint(exc):
    """Return a fixed diagnostic label, never the raw exception or secret."""
    message = str(exc).lower()
    if 'api_key_invalid' in message or 'api key not valid' in message or 'invalid api key' in message or 'api key is invalid' in message:
        return 'invalid_api_key'
    if 'location' in message and ('not supported' in message or 'unsupported' in message or 'not available' in message):
        return 'unsupported_location'
    if 'billing' in message or 'free tier' in message or 'prepay' in message:
        return 'billing_or_tier_configuration'
    if 'candidate_count' in message or 'candidatecount' in message or 'multiple candidates' in message:
        return 'candidate_count_rejected'
    if 'schema' in message or 'additionalproperties' in message or 'minlength' in message:
        return 'response_schema_rejected'
    if 'temperature' in message:
        return 'temperature_rejected'
    if 'model' in message and ('not found' in message or 'not supported' in message or 'not available' in message):
        return 'model_unavailable_or_unsupported'
    if error_status(exc) == 400:
        return 'unclassified_bad_request'
    return None


def api_json_schema(schema):
    """Use JSON Schema transport; retain unsupported string constraints locally.

    Only remove string length constraints from schema nodes (not property names).
    Pydantic still validates the original complete schema after generation.
    """
    def clean(node):
        if not isinstance(node, dict):
            return node
        result = {k: v for k, v in node.items() if k not in {'minLength', 'maxLength'}}
        for key in ('properties', '$defs', 'definitions', 'patternProperties'):
            if isinstance(result.get(key), dict):
                result[key] = {k: clean(v) for k, v in result[key].items()}
        for key in ('items', 'additionalProperties', 'not', 'if', 'then', 'else'):
            if isinstance(result.get(key), dict):
                result[key] = clean(result[key])
        for key in ('anyOf', 'oneOf', 'allOf', 'prefixItems'):
            if isinstance(result.get(key), list):
                result[key] = [clean(v) for v in result[key]]
        return result
    return clean(schema.model_json_schema())


def is_retryable(exc):
    code = error_status(exc)
    if code is not None:
        return code in {408, 429, 500, 502, 503, 504}
    if isinstance(exc, (TimeoutError, ConnectionError)):
        return True
    try:
        import httpx
        return isinstance(exc, (httpx.TimeoutException, httpx.NetworkError))
    except ImportError:
        return False


class GeminiClient:
    def __init__(self, settings: GeminiSettings, log_path: Path, *, client=None, sleep=time.sleep):
        self.settings = settings
        self.log_path = Path(log_path)
        self.sleep = sleep
        if client is None:
            key = os.getenv('GEMINI_API_KEY', '').strip()
            if not key or key == 'YOUR_GEMINI_API_KEY':
                raise ValueError('Configure GEMINI_API_KEY in .env first.')
            from google import genai
            from google.genai import types
            # Disable SDK retries so each wrapper attempt has one SDK dispatch.
            client = genai.Client(api_key=key, vertexai=False, http_options=types.HttpOptions(
                api_version='v1beta', timeout=settings.timeout_ms,
                retry_options=types.HttpRetryOptions(attempts=1)))
        self.client = client

    @classmethod
    def from_project(cls, root: Path):
        return cls(GeminiSettings.from_project(root), root / 'outputs/metrics/gemini_api_attempts.jsonl')

    def close(self):
        close = getattr(self.client, 'close', None)
        if callable(close):
            close()

    def _log(self, record):
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.log_path.open('a', encoding='utf-8') as f:
            f.write(json.dumps(record, ensure_ascii=False) + '\n')

    def generate(self, prompt: str, schema: type[T], *, system_instruction: str | None = None,
                 label: str = 'generation') -> GenerationResult:
        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError('Prompt must be non-empty text.')
        if not isinstance(schema, type) or not issubclass(schema, BaseModel):
            raise TypeError('Schema must be a Pydantic model class.')
        # Do not log prompts, responses, keys, or raw exception messages.
        # Keep label restricted to safe experiment identifiers.
        if not isinstance(label, str) or not label or len(label) > 100 or not all(c.isalnum() or c in '_-.' for c in label):
            raise ValueError('Label must be a safe experiment identifier.')
        rid = uuid.uuid4().hex
        started = time.perf_counter()
        config = dict(temperature=self.settings.temperature,
                      max_output_tokens=self.settings.max_output_tokens,
                      response_mime_type='application/json',
                      response_json_schema=api_json_schema(schema))
        if system_instruction:
            config['system_instruction'] = system_instruction
        for attempt in range(1, self.settings.max_retries + 2):
            t = time.perf_counter()
            record = dict(request_id=rid, label=label, attempt=attempt,
                          timestamp_utc=datetime.now(timezone.utc).isoformat(), model=self.settings.model)
            try:
                response = self.client.models.generate_content(model=self.settings.model, contents=prompt, config=config)
            except Exception as exc:
                status = error_status(exc)
                hint = api_error_hint(exc)
                retry = is_retryable(exc) and attempt <= self.settings.max_retries
                self._log({**record, 'status':'api_error', 'http_status':status,
                           'error_type':type(exc).__name__, 'diagnostic':hint, 'will_retry':retry,
                           'latency_ms':(time.perf_counter()-t)*1000, 'usage':usage_counts(None)})
                if not retry:
                    raise GenerationError('api_error', rid, status, hint) from None
                self.sleep(min(30, 2 ** attempt))
                continue
            usage = usage_counts(response)
            reason = finish_reason(response)
            details = {**record, 'http_status':200, 'finish_reason':reason, 'usage':usage,
                       'model_version':_get(response,'model_version'), 'response_id':_get(response,'response_id')}
            try:
                if reason != 'STOP':
                    raise ValueError('non_stop_finish')
                text = response.text
                if not isinstance(text, str) or not text.strip():
                    raise ValueError('empty_output')
                data = schema.model_validate_json(text, strict=True)
            except (ValidationError, ValueError, TypeError, AttributeError) as exc:
                self._log({**details, 'status':'invalid_response', 'error_type':type(exc).__name__,
                           'will_retry':False, 'latency_ms':(time.perf_counter()-t)*1000})
                raise GenerationError('invalid_response', rid, 200) from None
            self._log({**details,'status':'success','will_retry':False,'latency_ms':(time.perf_counter()-t)*1000})
            return GenerationResult(rid, self.settings.model, details['model_version'], data, usage, attempt,
                                    (time.perf_counter()-started)*1000, reason)
        raise AssertionError('Unreachable')
