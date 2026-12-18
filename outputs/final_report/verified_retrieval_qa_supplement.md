# Final report: locally verified retrieval and QA supplement

No additional inference. Scores use the original qrels and requested K. Held-out prefixes are truncated from the frozen ranking; no new searches.

## Selected retrieval configuration

```json
{
  "method": "semantic_faiss",
  "variant_id": "semantic_faiss_f2",
  "tfidf_min_score": null,
  "semantic_min_score": 0.4,
  "rrf_constant": null,
  "candidate_depth": 10,
  "top_k": 10,
  "config_id": "semantic_faiss_f2_k10"
}
```

## Development comparison (9 answerable questions)

| K | Metric | TF-IDF | FAISS | n |
|---:|---|---:|---:|---:|
| 1 | precision_at_k | 0.7778 | 0.6667 | 9 |
| 1 | recall_at_k | 0.4352 | 0.3796 | 9 |
| 1 | mrr_at_k | 0.7778 | 0.6667 | 9 |
| 1 | hit_rate_at_k | 0.7778 | 0.6667 | 9 |
| 1 | document_precision_at_k | 0.8889 | 0.7778 | 9 |
| 1 | document_recall_at_k | 0.7222 | 0.6111 | 9 |
| 1 | document_mrr_at_k | 0.8889 | 0.7778 | 9 |
| 1 | document_hit_rate_at_k | 0.8889 | 0.7778 | 9 |
| 1 | evidence_coverage_at_k | 0.5556 | 0.5000 | 9 |
| 1 | complete_evidence_at_k | 0.4444 | 0.3333 | 9 |
| 3 | precision_at_k | 0.4815 | 0.4815 | 9 |
| 3 | recall_at_k | 0.6759 | 0.6574 | 9 |
| 3 | mrr_at_k | 0.7778 | 0.7222 | 9 |
| 3 | hit_rate_at_k | 0.7778 | 0.7778 | 9 |
| 3 | document_precision_at_k | 0.6481 | 0.7778 | 9 |
| 3 | document_recall_at_k | 1.0000 | 0.8889 | 9 |
| 3 | document_mrr_at_k | 0.9444 | 0.8333 | 9 |
| 3 | document_hit_rate_at_k | 1.0000 | 0.8889 | 9 |
| 3 | evidence_coverage_at_k | 0.7222 | 0.7222 | 9 |
| 3 | complete_evidence_at_k | 0.6667 | 0.6667 | 9 |
| 5 | precision_at_k | 0.3556 | 0.3333 | 9 |
| 5 | recall_at_k | 0.7778 | 0.7407 | 9 |
| 5 | mrr_at_k | 0.7778 | 0.7222 | 9 |
| 5 | hit_rate_at_k | 0.7778 | 0.7778 | 9 |
| 5 | document_precision_at_k | 0.5963 | 0.7222 | 9 |
| 5 | document_recall_at_k | 1.0000 | 1.0000 | 9 |
| 5 | document_mrr_at_k | 0.9444 | 0.8889 | 9 |
| 5 | document_hit_rate_at_k | 1.0000 | 1.0000 | 9 |
| 5 | evidence_coverage_at_k | 0.7778 | 0.7778 | 9 |
| 5 | complete_evidence_at_k | 0.7778 | 0.7778 | 9 |
| 10 | precision_at_k | 0.1778 | 0.1889 | 9 |
| 10 | recall_at_k | 0.7778 | 0.8889 | 9 |
| 10 | mrr_at_k | 0.7778 | 0.7333 | 9 |
| 10 | hit_rate_at_k | 0.7778 | 0.8889 | 9 |
| 10 | document_precision_at_k | 0.4463 | 0.6481 | 9 |
| 10 | document_recall_at_k | 1.0000 | 1.0000 | 9 |
| 10 | document_mrr_at_k | 0.9444 | 0.8889 | 9 |
| 10 | document_hit_rate_at_k | 1.0000 | 1.0000 | 9 |
| 10 | evidence_coverage_at_k | 0.7778 | 0.8889 | 9 |
| 10 | complete_evidence_at_k | 0.7778 | 0.8889 | 9 |

## Selected development configuration metrics

| Metric | Value |
|---|---:|
| precision_at_k | 0.1889 |
| recall_at_k | 0.8889 |
| mrr_at_k | 0.7333 |
| hit_rate_at_k | 0.8889 |
| document_precision_at_k | 0.6481 |
| document_recall_at_k | 1.0000 |
| document_mrr_at_k | 0.8889 |
| document_hit_rate_at_k | 1.0000 |
| evidence_coverage_at_k | 0.8889 |
| complete_evidence_at_k | 0.8889 |
| no_answer_context_return_rate | 0.0000 |
| mean_context_words | 1317.0833 |
| mean_returned_chunks | 7.5000 |

## Formal held-out retrieval results (45 answerable questions)

| K | Precision | Recall | MRR | Doc precision | Doc recall | Doc MRR | Doc hit rate | Evidence coverage | Complete evidence |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.2889 | 0.2407 | 0.2889 | 0.7556 | 0.5889 | 0.7556 | 0.7556 | 0.2556 | 0.2444 |
| 3 | 0.2296 | 0.4759 | 0.4222 | 0.6370 | 0.8889 | 0.8556 | 0.9556 | 0.4815 | 0.4222 |
| 5 | 0.1778 | 0.6148 | 0.4522 | 0.6407 | 0.9667 | 0.8722 | 1.0000 | 0.6259 | 0.5556 |
| 10 | 0.1111 | 0.7481 | 0.4692 | 0.5907 | 1.0000 | 0.8722 | 1.0000 | 0.7815 | 0.7333 |

## Quality assurance

Status: PASS
Test counts: {"total": 156, "passed": 156, "failed": 0, "errors": 0, "skipped": 0}
Timestamp (UTC): 2026-12-06T14:36:30.171407+00:00
Environment: Python 3.13.5; Windows
