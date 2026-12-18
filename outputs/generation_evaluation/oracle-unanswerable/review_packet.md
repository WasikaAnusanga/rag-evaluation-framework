# Oracle generation review packet

Read each question, reference, response, and the exact supplied sources. Use the CSV to record independent judgments. Do not use the reference as evidence of faithfulness.

Review columns:
- relevant_source_ids: S1;S3 or NONE. A relevant chunk supports at least part of the requested substantive answer in the correct version/condition. Topic overlap alone is not sufficient.
- claim_judgments: one atomic factual claim per line, or separate entries with ;;. Example: supported | Atlas starts at 09:30 | S1 ;; unsupported | Fee is $20 | no fee stated. For a contradiction use contradicted | claim | S2. Use NONE if the parsed response makes no substantive factual claims (pure abstention); NA only when no parsed response exists.
- Score correctness independently of status: 1 = fully matches the expected substantive answer and appropriately acknowledges unavailable information; 0.5 = meaningful correct portion but incomplete or minor errors; 0 = wrong central answer, unsupported guess for an unanswerable question, or inappropriate refusal with no correct substantive answer. Correct abstention for an unanswerable question is 1. Compare to the reference and evidence, not wording.
- review_notes: justify the correctness and context relevance decisions; note ambiguous labels. reviewed: set 1 only after completing the review. No parsed response: claims and correctness stay NA, but review context and explain failure.
- Faithfulness judges only the supplied context (including version metadata); do not rely on outside knowledge or the reference. Unsupported means not established by supplied evidence, not necessarily false. Contradicted means supplied evidence directly conflicts with the claim. Include all substantive factual claims, including wrong claims and off-topic claims; omit pure statements about missing context. Assess missing-information adequacy in correctness.

## TU01 — unanswerable

Question: What is the measured multiprocessing startup latency in milliseconds on GR-PROD-A17?

Reference answer: The supplied collection does not establish the measured latency on GR-PROD-A17. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["the measured latency on GR-PROD-A17"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The requested information regarding the measured multiprocessing startup latency on GR-PROD-A17 is unavailable in the supplied context.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "measured multiprocessing startup latency on GR-PROD-A17"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU02 — unanswerable

Question: What maximum thread count did GR-EXEC-B22 configure in production yesterday?

Reference answer: The supplied collection does not establish GR-EXEC-B22 production configuration. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-EXEC-B22 production configuration"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided context does not contain information regarding the thread count configuration for GR-EXEC-B22.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "maximum thread count for GR-EXEC-B22"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU03 — unanswerable

Question: What exact path does our GR-PATH-C03 service use for its recruitment exports?

Reference answer: The supplied collection does not establish GR-PATH-C03 export path. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-PATH-C03 export path"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided context does not contain information regarding the recruitment export path for the GR-PATH-C03 service.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "The exact path used by the GR-PATH-C03 service for recruitment exports."
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU04 — unanswerable

Question: What was the peak queue depth for the GR-QUEUE-D19 workload?

Reference answer: The supplied collection does not establish GR-QUEUE-D19 peak depth. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-QUEUE-D19 peak depth"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided context does not contain information regarding the peak queue depth for the GR-QUEUE-D19 workload.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "peak queue depth for the GR-QUEUE-D19 workload"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU05 — unanswerable

Question: Which temporary directory is mounted in GR-CONTAINER-E08?

Reference answer: The supplied collection does not establish GR-CONTAINER-E08 mount path. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-CONTAINER-E08 mount path"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided context does not contain information regarding the temporary directory mounted in GR-CONTAINER-E08.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "temporary directory mounted in GR-CONTAINER-E08"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU06 — unanswerable

Question: What percentage of GR-ASYNC-F07 tasks timed out in the last load test?

Reference answer: The supplied collection does not establish GR-ASYNC-F07 timeout percentage. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-ASYNC-F07 timeout percentage"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The information regarding the percentage of GR-ASYNC-F07 tasks that timed out in the last load test is unavailable in the supplied context.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "percentage of GR-ASYNC-F07 tasks that timed out in the last load test"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU07 — unanswerable

Question: What is the schema version of the GR-SQLITE-G16 production database?

Reference answer: The supplied collection does not establish GR-SQLITE-G16 schema version. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-SQLITE-G16 schema version"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The schema version of the GR-SQLITE-G16 production database is unavailable in the supplied context.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "schema version of the GR-SQLITE-G16 production database"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU08 — unanswerable

Question: What type-checker rules did our GR-TYPING-H02 team enable?

Reference answer: The supplied collection does not establish GR-TYPING-H02 team rules. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-TYPING-H02 team rules"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided context does not contain information regarding the type-checker rules enabled by the GR-TYPING-H02 team.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "type-checker rules enabled by the GR-TYPING-H02 team"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU09 — unanswerable

Question: What is the exact GPU memory used by the GR-EMBED-I03 embedding service?

Reference answer: The supplied collection does not establish GR-EMBED-I03 GPU memory. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-EMBED-I03 GPU memory"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided context does not contain information regarding the GPU memory usage of the GR-EMBED-I03 embedding service.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "GPU memory usage of the GR-EMBED-I03 embedding service"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU10 — unanswerable

Question: What are the official acceptance criteria for the internal GR-RAG-J18 release?

Reference answer: The supplied collection does not establish GR-RAG-J18 acceptance criteria. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-RAG-J18 acceptance criteria"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided context does not contain information regarding the official acceptance criteria for the internal GR-RAG-J18 release.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "official acceptance criteria for the internal GR-RAG-J18 release"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU11 — unanswerable

Question: What was the mean precision@5 in the GR-EVAL-K09 experiment?

Reference answer: The supplied collection does not establish GR-EVAL-K09 measured precision. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-EVAL-K09 measured precision"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The mean precision@5 for the GR-EVAL-K09 experiment is unavailable in the provided context.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "mean precision@5 for the GR-EVAL-K09 experiment"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU12 — unanswerable

Question: Which API credential rotation date is recorded for GR-API-L11?

Reference answer: The supplied collection does not establish GR-API-L11 credential rotation date. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-API-L11 credential rotation date"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The requested information regarding the API credential rotation date for GR-API-L11 is unavailable in the provided context.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "API credential rotation date for GR-API-L11"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU13 — unanswerable

Question: How many resumes are in the GR-HR-M12 evaluation dataset?

Reference answer: The supplied collection does not establish GR-HR-M12 resume count. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-HR-M12 resume count"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided context does not contain information regarding the number of resumes in the GR-HR-M12 evaluation dataset.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "The number of resumes in the GR-HR-M12 evaluation dataset."
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU14 — unanswerable

Question: What is the current subscription price of the GR-CLOUD-N05 hosting plan?

Reference answer: The supplied collection does not establish GR-CLOUD-N05 subscription price. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-CLOUD-N05 subscription price"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The current subscription price for the GR-CLOUD-N05 hosting plan is unavailable in the provided context.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "subscription price of the GR-CLOUD-N05 hosting plan"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---

## TU15 — unanswerable

Question: What is the official service-level target for GR-SLA-O14 database recovery?

Reference answer: The supplied collection does not establish GR-SLA-O14 recovery target. State that the information is unavailable from the documents.

Expected behaviour: abstain

Missing information: ["GR-SLA-O14 recovery target"]

Reviewed evidence requirements:

Pipeline outcome: success

Raw parsed response:
```json
{
  "answer": "The provided context does not contain information regarding the official service-level target for GR-SLA-O14 database recovery.",
  "status": "insufficient_information",
  "citations": [],
  "missing_information": [
    "official service-level target for GR-SLA-O14 database recovery"
  ]
}
```

Contract issues: []

### Supplied context (only this is evidence for faithfulness)

(No context returned.)

---
