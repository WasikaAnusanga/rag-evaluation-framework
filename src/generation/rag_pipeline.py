"""Step 15: compose frozen retrieval, grounded prompts and Gemini generation."""
from __future__ import annotations
from pathlib import Path
from dataclasses import asdict
from datetime import datetime, timezone
import time
import uuid
import json
from src.generation.gemini_client import GeminiClient, GenerationError
from src.generation.rag_prompt import (PROMPT_VERSION, RAGAnswer, build_prompt,
    validate_response, resolve_citations)
from src.retrieval.retrieval_optimizer import OptimizedRetriever, sha256, CONFIG_PATH


class RAGPipeline:
    def __init__(self, retriever, client=None):
        self.retriever = retriever
        self.client = client
        self.config = dict(retriever.config)

    @classmethod
    def load(cls, root, *, live=False):
        root = Path(root)
        retriever = OptimizedRetriever.load(root)
        client = GeminiClient.from_project(root) if live else None
        return cls(retriever, client)

    def close(self):
        if self.client is not None:
            self.client.close()

    def answer(self, question, *, label='rag_query'):
        """No evaluation labels accepted; do not expose invalid answers as validated."""
        if not isinstance(question, str) or not question.strip():
            raise ValueError('Question must be non-empty text.')
        start = time.perf_counter()
        hits = self.retriever.search(question)
        retrieval_ms = (time.perf_counter() - start) * 1000
        if len(hits) > self.config['top_k']:
            raise ValueError('Retrieved context exceeds frozen Top-K.')
        return self.answer_with_context(question, hits, label=label,
                    context_mode='retrieved', retrieval_ms=retrieval_ms)

    def answer_with_context(self, question, hits, *, label='rag_query',
                            context_mode='provided', retrieval_ms=None):
        """Reusable generation interface; supplied contexts reserved for later oracle tests."""
        start = time.perf_counter()
        hits = list(hits)
        bundle = build_prompt(question, hits)
        record = dict(record_id=uuid.uuid4().hex, timestamp_utc=datetime.now(timezone.utc).isoformat(),
            label=label, question=question, context_mode=context_mode,
            retrieval_config=dict(self.config), prompt_version=PROMPT_VERSION,
            prompt_sha256=bundle.prompt_sha256, system_instruction=bundle.system_instruction,
            prompt=bundle.prompt, sources=list(bundle.sources), retrieved_chunks=hits,
            retrieved_chunk_ids=[h['chunk_id'] for h in hits], source_count=len(hits),
            context_words=sum(len(h['text'].split()) for h in hits),
            prompt_characters=len(bundle.prompt)+len(bundle.system_instruction),
            retrieval_ms=retrieval_ms, response=None, validated_answer=None,
            resolved_citations=[], contract_pass=None, contract_issues=[],
            transport_status='not_called', outcome='preview', generation=None)
        if self.client is not None:
            try:
                result = self.client.generate(bundle.prompt, RAGAnswer,
                            system_instruction=bundle.system_instruction, label=label)
                response = result.data
                issues = validate_response(response, bundle)
                metadata = result.to_dict(); metadata.pop('data')
                record.update(response=response.model_dump(mode='json'), generation=metadata,
                    transport_status='success', contract_pass=not issues, contract_issues=issues,
                    outcome='success' if not issues else 'contract_failure')
                if not issues:
                    record['validated_answer'] = response.answer
                    record['resolved_citations'] = resolve_citations(response, bundle)
            except GenerationError as exc:
                record.update(transport_status=exc.kind, outcome=exc.kind,
                    generation=dict(request_id=exc.request_id, http_status=exc.status_code,
                                    diagnostic=exc.hint), contract_pass=None)
        record['total_latency_ms'] = (time.perf_counter()-start)*1000 + (retrieval_ms or 0)
        # No fabricated answers in preview mode, even when context is empty.
        return record
