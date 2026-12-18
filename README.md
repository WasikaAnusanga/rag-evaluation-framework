# RAG Evaluation Framework

### A Comprehensive Evaluation of Retrieval-Augmented Generation Systems

![Python](https://img.shields.io/badge/Python-3.13-blue)
![Gemini](https://img.shields.io/badge/LLM-Gemini%20Flash%20Lite-blue)
![FAISS](https://img.shields.io/badge/Vector%20Search-FAISS-green)
![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-red)
![Testing](https://img.shields.io/badge/Testing-Pytest-orange)
![Evaluation](https://img.shields.io/badge/Evaluation-60%20Held--Out%20Questions-brightgreen)

**Individual Project — Data Science**


**Project Type:** Retrieval-Augmented Generation, Natural Language Processing and LLM Evaluation

---

## 1. Project Overview

Retrieval-Augmented Generation (RAG) combines information retrieval with large language model generation to produce responses grounded in external knowledge sources.

Although RAG systems can improve factual reliability, their performance depends on the quality of document retrieval, evidence selection, prompt construction, answer generation and citation attribution.

This project implements a comprehensive and reproducible evaluation framework to investigate these components independently and collectively.

The framework evaluates whether a RAG system can:

- Retrieve relevant supporting documents and passages.
- Generate factually correct answers.
- Ground generated claims in supplied evidence.
- Provide appropriate supporting citations.
- Recognise insufficient information.
- Distinguish version-dependent information.
- Avoid unsupported factual claims.
- Correctly classify response statuses.

The project also implements oracle-context evaluation to investigate whether observed generation failures can be resolved by supplying complete supporting evidence.

An interactive Streamlit application provides access to the experimental results and demonstrates the complete RAG pipeline.

---

## 2. Key Results

The final held-out evaluation contains 60 independently reviewed questions distributed equally across four question categories.

Each question was evaluated under two context conditions:

1. Original retrieval-based RAG.
2. Oracle evidence-controlled context.

### Overall Performance

| Evaluation Metric | Original RAG | Oracle Context |
|---|---:|---:|
| End-to-end answer correctness | 95.00% | 100.00% |
| End-to-end status accuracy | 86.67% | 91.67% |
| Macro faithfulness | 96.90% | 100.00% |
| Pooled faithfulness | 93.94% | 100.00% |
| Macro context relevance | 16.54% | 98.89% |
| Macro citation accuracy | 92.25% | 100.00% |
| Response contract success | 100.00% | 100.00% |
| Hallucinated response rate | 5.00% | 0.00% |
| Abstention precision | 88.24% | 100.00% |
| Abstention recall | 100.00% | 100.00% |
| Over-abstention rate | 4.44% | 0.00% |

The oracle experiment improved mean answer correctness by 5.00 percentage points and resolved all four original substantive answer failures.

However, five conflict-status classification errors remained under oracle context.

This demonstrates that complete supporting evidence does not necessarily guarantee correct structured response classification.

### Answer Correctness Comparison

![Answer Correctness Comparison](outputs/visualisations/step23/54_end_to_end_correctness_comparison.png)

### Response Status Accuracy Comparison

![Status Accuracy Comparison](outputs/visualisations/step23/55_end_to_end_status_accuracy_comparison.png)

---

## 3. Project Objectives

The primary objective is to develop a systematic framework for evaluating the retrieval and generation components of a RAG system.

The specific objectives are:

1. Construct a version-controlled document knowledge base.
2. Develop an independently reviewed evaluation dataset.
3. Implement lexical and semantic retrieval methods.
4. Compare retrieval effectiveness using standard information retrieval metrics.
5. Optimise retrieval parameters using development data only.
6. Integrate a structured and grounded LLM generation pipeline.
7. Evaluate generation quality across multiple question categories.
8. Investigate retrieval and generation failures using oracle context.
9. Develop reproducible evaluation reports and visualisations.
10. Implement automated testing and an interactive demonstration.

---

## 4. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.13 |
| Data processing | Pandas, NumPy |
| Statistical analysis | SciPy |
| Lexical retrieval | Scikit-learn TF-IDF |
| Semantic embeddings | Sentence Transformers |
| Embedding model | all-MiniLM-L6-v2 |
| Vector similarity search | FAISS |
| Language model | gemini-3.1-flash-lite |
| LLM integration | Google Gen AI SDK |
| Structured response validation | Pydantic |
| Document processing | Beautiful Soup, lxml |
| Configuration management | YAML, JSON, python-dotenv |
| Visualisation | Matplotlib, Seaborn |
| Interactive application | Streamlit |
| Experiment analysis | Jupyter Notebook |
| Automated testing | Pytest |

---

## 5. System Architecture

```mermaid
flowchart TD
    A[Official Python Documentation] --> B[Document Processing]
    B --> C[Document Chunking]

    C --> D[TF-IDF Index]
    C --> E[Semantic Embeddings]
    E --> F[FAISS Vector Index]

    G[User Question] --> H[Frozen Optimised Retriever]
    D --> H
    F --> H

    H --> I[Retrieved Context]
    I --> J[Grounded Prompt Construction]
    G --> J

    J --> K[Gemini Language Model]
    K --> L[Structured Response Validation]
    L --> M[Generated Answer and Citations]

    N[Reviewed Evaluation Dataset] --> O[Retrieval Evaluation]
    I --> O

    N --> P[Generation Evaluation]
    M --> P

    N --> Q[Oracle Evidence Selection]
    C --> Q
    Q --> J

    O --> R[Failure Diagnosis]
    P --> R
    R --> S[Evaluation Visualisations]
    S --> T[Streamlit Dashboard]
```

The system architecture separates document processing, retrieval, generation, evaluation and presentation components.

This modular design supports independent testing, reproducible experiments and detailed failure investigation.

---

## 6. Knowledge Base

The document collection consists of official Python documentation from two versions:

- Python 3.11
- Python 3.14

Eight Python standard library documentation topics are included for each version.

| Documentation Topic | Main Area |
|---|---|
| multiprocessing | Process-based concurrency |
| concurrent.futures | Concurrent task execution |
| pathlib | Object-oriented filesystem paths |
| queue | Thread-safe queues |
| tempfile | Temporary files and directories |
| asyncio tasks | Asynchronous programming |
| sqlite3 | SQLite database operations |
| typing | Type hints and annotations |

The resulting knowledge base contains 16 version-specific source documents.

### Documentation Sources

- https://docs.python.org/3.11/library/
- https://docs.python.org/3.14/library/

The captured document collection is preserved locally to ensure that subsequent documentation updates do not alter the experimental evidence.

### Document Processing

The document preparation pipeline performs:

- HTML document collection.
- Removal of irrelevant navigation content.
- Extraction of substantive documentation.
- Preservation of API signatures and code examples.
- Extraction of section headings.
- Document and version identification.
- Structured block creation.
- Document chunking.
- Metadata preservation.
- Artifact checksum generation.

### Chunking Configuration

| Parameter | Value |
|---|---|
| Target chunk length | 200 words |
| Chunk overlap | 40 words |
| Metadata | Preserved |
| Python version information | Preserved |
| Source URLs | Preserved |
| Evidence-span information | Preserved |

Chunks retain document identifiers, section titles, version metadata and source references.

This supports version-aware evidence evaluation and traceable citations.

---

## 7. Evaluation Dataset

The evaluation dataset contains 72 independently specified and reviewed questions.

The questions are divided into a development dataset and a held-out test dataset.

| Question Category | Development | Held-Out Test | Total |
|---|---:|---:|---:|
| Fully answerable | 3 | 15 | 18 |
| Partially answerable | 3 | 15 | 18 |
| Unanswerable | 3 | 15 | 18 |
| Conflicting information | 3 | 15 | 18 |
| Total | 12 | 60 | 72 |

### Fully Answerable Questions

Questions for which all required information is available in the document collection.

The expected response provides a complete and grounded answer with supporting citations.

### Partially Answerable Questions

Questions containing both available and unavailable information.

The expected response provides the supported information and explicitly acknowledges the missing information.

### Unanswerable Questions

Questions whose requested information cannot be established from the document collection.

The expected response appropriately abstains rather than inventing unsupported information.

### Conflicting Information Questions

Questions requiring comparison of materially different documented behaviours across Python versions or applicable conditions.

The expected response identifies the differences, explains the applicable conditions and provides appropriate supporting citations.

The project treats meaningful version-dependent differences as conflicting information for response classification purposes.

Such differences do not necessarily indicate contradictions within the same documentation version.

### Ground-Truth Annotations

Each evaluation record contains:

- Unique question identifier.
- Evaluation split.
- Question category.
- Question text.
- Reference answer.
- Expected response behaviour.
- Missing-information annotations.
- Relevant document identifiers.
- Relevant chunk identifiers.
- Required evidence groups.
- Evidence alternatives.
- Reviewed evidence spans.
- Review approval status.

Evidence groups represent required substantive components of an answer.

Alternative evidence passages within a group may provide equivalent support.

Multiple retrieved chunks may jointly cover a required evidence span.

---

## 8. Experimental Design

The project follows a development and held-out evaluation methodology.

The development dataset is used for:

- Retrieval method comparison.
- Retrieval parameter optimisation.
- Prompt development.
- Initial generation assessment.

The held-out dataset is used for:

- Final retrieval-based generation evaluation.
- Category-specific evaluation.
- Oracle-context comparison.
- Failure diagnosis.

The retrieval configuration and generation prompt are frozen before held-out evaluation.

Held-out results are not used for further parameter optimisation.

### Frozen Protocols

The experimental configuration is recorded in:

- `config/retrieval_config.json`
- `config/heldout_protocol.json`
- `config/oracle_protocol.json`

Artifact checksums are used to detect unintended modifications.

The original experiment outcomes, including unsuccessful predictions, are preserved.

---

## 9. Retrieval Implementation

### 9.1 TF-IDF Retrieval

TF-IDF provides the lexical retrieval baseline.

Document chunks and queries are represented using term-frequency and inverse-document-frequency features.

Cosine similarity is used to rank relevant document chunks.

This method provides an interpretable baseline for evaluating keyword-based retrieval effectiveness.

### 9.2 Semantic Embedding Retrieval

Semantic retrieval uses the Sentence Transformers model:

`all-MiniLM-L6-v2`

| Parameter | Configuration |
|---|---|
| Embedding dimensions | 384 |
| Maximum sequence length | 256 tokens |
| Token window overlap | 32 tokens |
| Embedding aggregation | Weighted window pooling |
| Vector normalisation | L2 |
| Vector data type | Float32 |
| Default execution device | CPU |

Long document chunks are processed using overlapping token windows to reduce information loss caused by sequence truncation.

### 9.3 FAISS Vector Index

FAISS provides semantic similarity search over normalised document embeddings.

The framework uses:

`IndexFlatIP`

Inner-product search over L2-normalised vectors corresponds to cosine similarity.

The index performs exact similarity search over the stored vectors.

### 9.4 Hybrid Retrieval

Hybrid retrieval combines lexical and semantic retrieval results using Reciprocal Rank Fusion.

The RRF score is calculated as:

    RRF(d) = sum(1 / (c + rank_i(d)))

Where:

- d represents a document chunk.
- c represents the rank fusion constant.
- rank_i(d) represents the chunk rank in retrieval method i.

Hybrid retrieval allows complementary lexical and semantic evidence to contribute to the final ranking.

---

## 10. Retrieval Evaluation Metrics

The framework evaluates both document retrieval and passage-level retrieval effectiveness.

| Metric | Description |
|---|---|
| Precision@K | Relevant chunks among the requested top K positions |
| Recall@K | Proportion of relevant chunks retrieved |
| MRR@K | Reciprocal rank of the first relevant result |
| Hit Rate@K | Whether at least one relevant result is retrieved |
| Document Precision@K | Relevant documents among unique retrieved documents |
| Document Recall@K | Proportion of relevant documents retrieved |
| Document MRR@K | Reciprocal rank of the first relevant document |
| Document Hit Rate@K | Whether at least one relevant document is retrieved |
| Evidence Coverage@K | Proportion of required evidence groups fully covered |
| Complete Evidence@K | Whether all required evidence groups are covered |

The evaluated retrieval depths are:

- K = 1
- K = 3
- K = 5
- K = 10

Retrieval relevance and evidence coverage metrics are undefined for questions without applicable ground-truth evidence.

Unanswerable questions are separately examined for unnecessary context retrieval.

### Development Retrieval Comparison

![Development Retrieval Comparison](outputs/visualisations/step23/52_development_retrieval_comparison.png)

---

## 11. Retrieval Parameter Optimisation

A total of 48 retrieval configurations were evaluated using the 12 development questions.

The evaluated configurations include:

- TF-IDF retrieval.
- Semantic FAISS retrieval.
- Hybrid Reciprocal Rank Fusion.
- Different retrieval depths.
- Lexical similarity thresholds.
- Semantic similarity thresholds.
- Rank fusion constants.

Configuration selection prioritises:

1. Required evidence coverage.
2. Complete evidence retrieval.
3. Retrieval precision.
4. Reduced context exposure for unanswerable questions.
5. Smaller retrieval and context budgets.
6. Configuration simplicity.

The selected configuration is frozen in:

`config/retrieval_config.json`

The selected configuration is loaded directly by the final RAG pipeline.

### Optimisation Trade-Off

![Retrieval Optimisation](outputs/visualisations/step23/53_development_optimisation_tradeoff.png)

No further retrieval parameter selection is performed using held-out results.

---

## 12. LLM Integration

The generation component uses the Google Gen AI SDK to interact with Gemini.

### Generation Configuration

| Parameter | Value |
|---|---|
| Model | gemini-3.1-flash-lite |
| Temperature | 0.0 |
| Maximum output tokens | 1024 |
| Request timeout | 120 seconds |
| Maximum additional retries | 3 |
| Response format | Structured JSON |
| Validation | Pydantic |
| Prompt version | rag-grounded-v2 |

The generation client implements:

- Environment-based API credentials.
- Structured response schemas.
- Response validation.
- Bounded retry handling.
- API error handling.
- Token usage recording.
- Generation latency recording.
- Sanitised API attempt logs.

API credentials are not hardcoded in the source code.

A temperature of zero reduces generation variability but does not guarantee identical responses across repeated requests.

---

## 13. Grounded Prompt Engineering

The RAG prompt instructs the language model to answer using only the supplied document context.

The generation prompt includes:

- User question.
- Source identifiers.
- Python version metadata.
- Document section information.
- Retrieved document content.

Reference answers, expected statuses, reviewer annotations and evidence-group labels are excluded from generation prompts.

### Structured Response Format

```json
{
  "answer": "Generated grounded answer",
  "status": "answered",
  "citations": ["S1", "S2"],
  "missing_information": []
}
```

### Response Status Definitions

| Status | Expected Behaviour |
|---|---|
| answered | The requested information is fully supported |
| partially_answered | Some requested information is supported |
| insufficient_information | The supplied context cannot establish the requested answer |
| conflicting_information | Materially different behaviours or conditions are identified |

The response contract validates required fields, citation identifiers, status-specific requirements and missing-information consistency.

Structural contract validation does not independently establish factual correctness or faithfulness.

---

## 14. End-to-End RAG Pipeline

The RAG pipeline integrates:

1. Question input validation.
2. Frozen retrieval configuration loading.
3. Document retrieval.
4. Supporting context construction.
5. Grounded prompt generation.
6. Gemini inference.
7. Structured response parsing.
8. Response contract validation.
9. Citation resolution.
10. Experiment record preservation.

The pipeline records:

- Original question.
- Retrieved document chunks.
- Source identifiers.
- Retrieval configuration.
- Prompt version and checksum.
- Generated response.
- Resolved citations.
- Contract validation result.
- API outcome.
- Token usage.
- Retrieval latency.
- Generation latency.
- Total execution latency.

Preview mode supports retrieval inspection without making a Gemini request.

Live mode requires explicit execution authorisation.

---

## 15. Generation Evaluation Methodology

Generated responses are evaluated using independently verified review annotations.

The methodology separates factual correctness, evidence grounding, citation quality and response classification.

### Answer Correctness

A three-level scoring rubric is applied:

| Score | Interpretation |
|---:|---|
| 1.0 | Fully correct answer |
| 0.5 | Meaningful partially correct or incomplete answer |
| 0.0 | Incorrect answer or inappropriate refusal |

Correct abstention on an unanswerable question receives a score of 1.0.

Mean answer correctness is calculated as:

    Sum of applicable correctness scores
    / Number of applicable responses

End-to-end correctness assigns zero to unsuccessful pipeline outcomes.

### Faithfulness

Generated substantive factual claims are classified as:

- Supported.
- Unsupported.
- Contradicted.

Faithfulness is calculated as:

    Supported factual claims / Total factual claims

Macro faithfulness averages applicable question-level faithfulness scores.

Pooled faithfulness combines claim counts across responses.

Reference answers are not used as evidence of generation faithfulness.

### Hallucination Evaluation

The claim-level hallucination rate is calculated as:

    Unsupported and contradicted claims
    / Total factual claims

The response-level hallucination rate measures the proportion of parsed responses containing at least one unsupported or contradicted factual claim.

Factually correct statements may still be classified as unsupported when they cannot be established from the supplied context.

### Context Relevance

Context relevance is calculated as:

    Relevant supplied chunks / Total supplied chunks

Context relevance is undefined when no context is supplied.

### Citation Evaluation

Citation evaluation includes:

- Citation validity.
- Citation accuracy.
- Claim citation coverage.

Citation accuracy measures the proportion of distinct generated citations that support at least one substantive generated claim.

Claim citation coverage measures the proportion of supported claims associated with at least one supporting cited source.

Valid source identifiers do not necessarily establish appropriate substantive attribution.

### Abstention Evaluation

The framework evaluates:

- Abstention precision.
- Abstention recall.
- Over-abstention rate.

Abstention precision measures the proportion of full abstentions associated with ground-truth unanswerable questions.

Abstention recall measures the proportion of parsed unanswerable responses classified as full abstentions.

Over-abstention measures the proportion of parsed answerable responses incorrectly assigned the insufficient_information status.

### Undefined Metrics

Metrics with empty applicable denominators remain undefined.

Undefined values are reported as N/A rather than artificially converted into zero or perfect scores.

This is particularly important for:

- Faithfulness without factual claims.
- Citation accuracy without citations.
- Context relevance without supplied context.
- Evidence coverage without required evidence groups.

API failures are recorded separately and are not automatically classified as hallucinations or abstentions.

### Review Process

The evaluation review records:

- Relevant source identifiers.
- Atomic factual claim judgments.
- Correctness scores.
- Reviewer explanations.
- Review approval.

AI-assisted semantic annotations are verified by the project reviewer before finalisation.

---

## 16. Held-Out Evaluation Results

The original RAG pipeline was evaluated using 60 held-out questions.

All 60 questions produced successfully parsed responses satisfying the structural response contract.

### Category-Level Performance

| Question Category | Correctness | Faithfulness | Context Relevance | Citation Accuracy | Status Accuracy |
|---|---:|---:|---:|---:|---:|
| Fully answerable | 96.67% | 97.78% | 16.67% | 100.00% | 100.00% |
| Partially answerable | 93.33% | 100.00% | 14.00% | 97.62% | 93.33% |
| Unanswerable | 100.00% | N/A | 0.00% | N/A | 100.00% |
| Conflicting information | 90.00% | 92.86% | 26.67% | 78.57% | 53.33% |

Faithfulness, context relevance and citation accuracy in this table use applicable question-level macro averages.

### Answer Correctness Distribution

| Correctness Category | Questions |
|---|---:|
| Fully correct | 56 |
| Partially correct | 2 |
| Incorrect | 2 |
| Total | 60 |

Mean answer correctness:

    (56 x 1.0 + 2 x 0.5 + 2 x 0.0) / 60
    = 95.00%

### Claim-Level Evaluation

| Claim Classification | Count |
|---|---:|
| Supported claims | 93 |
| Unsupported claims | 6 |
| Contradicted claims | 0 |
| Total factual claims | 99 |

Pooled faithfulness:

    93 / 99 = 93.94%

Three responses contained unsupported factual claims.

The response-level hallucination rate was 5.00%.

### Response Status Classification

The overall response status accuracy was 86.67%.

The system correctly classified 52 of the 60 questions.

The majority of status errors occurred in the conflicting-information category.

![Original Response Status Confusion Matrix](outputs/visualisations/step23/57_retrieved_status_confusion.png)

### Unanswerable Question Performance

All 15 unanswerable questions received correct abstentions.

Seven unanswerable questions received irrelevant retrieved context, while eight received no context.

The retriever returned a total of 46 irrelevant chunks for these questions.

No unsupported factual claims were generated for the unanswerable category.

### Main Held-Out Findings

- High overall substantive answer correctness.
- Strong abstention effectiveness.
- Low observed response-level hallucination rate.
- Limited retrieval context relevance.
- Incorrect citation attribution in some responses.
- Persistent difficulty classifying version-dependent differences.

---

## 17. Oracle Context Evaluation

Oracle-context evaluation investigates whether supplying complete supporting evidence improves generation performance.

The oracle bypasses normal similarity-based retrieval and selects canonical document chunks using reviewed ground-truth evidence annotations.

All 60 held-out questions are evaluated again.

| Question Category | Oracle Questions | Context Condition |
|---|---:|---|
| Fully answerable | 15 | Complete required evidence |
| Partially answerable | 15 | Complete evidence for supported information |
| Unanswerable | 15 | Empty context |
| Conflicting information | 15 | Evidence for required versions and conditions |

The oracle uses deterministic evidence selection and verifies complete required evidence-group coverage before generation.

The same language model, generation settings, prompt version and scoring rubric are retained.

Reference answers are not supplied to the model.

### Oracle Evaluation Results

| Metric | Result |
|---|---:|
| End-to-end correctness | 100.00% |
| End-to-end status accuracy | 91.67% |
| Macro faithfulness | 100.00% |
| Pooled faithfulness | 100.00% |
| Macro context relevance | 98.89% |
| Macro citation accuracy | 100.00% |
| Hallucinated response rate | 0.00% |
| Over-abstention rate | 0.00% |
| Response contract success | 100.00% |

All 93 substantive factual claims in oracle responses were supported by the supplied context.

All 62 generated citations supported at least one factual claim.

### Category-Level Oracle Performance

| Question Category | Correctness | Status Accuracy |
|---|---:|---:|
| Fully answerable | 100.00% | 100.00% |
| Partially answerable | 100.00% | 100.00% |
| Unanswerable | 100.00% | 100.00% |
| Conflicting information | 100.00% | 66.67% |

![Oracle Response Status Confusion Matrix](outputs/visualisations/step23/58_oracle_status_confusion.png)

### Paired Correctness Improvement

| Question | Original Correctness | Oracle Correctness |
|---|---:|---:|
| TF07 | 50% | 100% |
| TP08 | 0% | 100% |
| TC12 | 0% | 100% |
| TC13 | 50% | 100% |

Four questions improved, 56 remained unchanged and none experienced reduced substantive correctness.

![Paired Correctness Changes](outputs/visualisations/step23/62_paired_correctness_changes.png)

### Context Efficiency

| Question Category | Original Chunks | Oracle Chunks |
|---|---:|---:|
| Fully answerable | 150 | 15 |
| Partially answerable | 150 | 16 |
| Unanswerable | 46 | 0 |
| Conflicting information | 150 | 32 |
| Total | 496 | 63 |

The total supplied document chunk count decreased by 87.30% under oracle context.

![Context Size Comparison](outputs/visualisations/step23/61_context_size_comparison.png)

The oracle uses reviewed ground-truth information and is therefore not a deployable retrieval mechanism.

The experiment is diagnostic rather than a budget-matched comparison of deployable retrieval algorithms.

---

## 18. Failure Diagnosis

Failure diagnosis compares original and oracle responses at the question level.

The framework investigates:

- Missing relevant documents.
- Missing supporting passages.
- Incomplete evidence-group coverage.
- Irrelevant context exposure.
- Substantive answer errors.
- Unsupported factual claims.
- Contradicted factual claims.
- Incorrect response status classification.
- Over-abstention.
- Incorrect citation attribution.
- Response contract violations.
- API and response parsing failures.

Failure indicators may overlap.

A question containing multiple failure indicators is not counted as multiple independent failed questions.

### Important Failure Cases

| Question | Original Issue | Oracle Outcome |
|---|---|---|
| TF07 | Incomplete sqlite3.Row answer | Complete answer recovered |
| TF08 | Unsupported type-annotation claim | Grounded response |
| TP08 | Missing TYPE_CHECKING evidence | Correct partial answer |
| TC07 | Unsupported older-version claim | Grounded comparison |
| TC08 | Unsupported version-history claims | Grounded comparison |
| TC12 | Missing as_completed evidence | Correct substantive comparison |
| TC13 | Incomplete eager_start comparison | Complete answer recovered |

### Persistent Classification Failures

Five oracle responses contained incorrect conflict statuses despite complete substantive correctness.

The affected questions were:

- TC01
- TC03
- TC04
- TC08
- TC12

These responses were classified as answered instead of conflicting_information.

This demonstrates a remaining instruction-following or response classification limitation.

### Failure Indicator Comparison

| Failure Indicator | Original RAG | Oracle Context |
|---|---:|---:|
| Substantive correctness failures | 4 | 0 |
| Response status errors | 8 | 5 |
| Responses containing unsupported claims | 3 | 0 |
| Over-abstentions | 2 | 0 |
| Response contract failures | 0 | 0 |

![Failure Rate Comparison](outputs/visualisations/step23/60_failure_rate_comparison.png)

### Diagnostic Interpretation

The recovery of substantive answer failures under complete oracle evidence supports retrieval-related failure hypotheses.

However, observed recovery does not conclusively establish that retrieval was the only cause.

Context length, ordering, evidence composition and generation variability may also influence the outcome.

Persistent conflict classification failures suggest that improving retrieval alone may not resolve all observed system limitations.

---

## 19. Evaluation Visualisations

The project generates 11 consolidated report-ready figures.

All figures are calculated from saved and verified experiment artifacts.

| Figure | Description |
|---:|---|
| 52 | Development retrieval comparison |
| 53 | Retrieval optimisation trade-off |
| 54 | End-to-end correctness comparison |
| 55 | End-to-end status accuracy comparison |
| 56 | Overall generation quality |
| 57 | Original response status confusion matrix |
| 58 | Oracle response status confusion matrix |
| 59 | Required evidence coverage comparison |
| 60 | Failure rate comparison |
| 61 | Context size comparison |
| 62 | Paired correctness changes |

The figures are exported in:

- PNG format at 300 DPI.
- SVG vector format.

All consolidated visualisations are available in:

`outputs/visualisations/step23/`

### Overall Generation Quality

![Generation Quality Overview](outputs/visualisations/step23/56_generation_quality_overview.png)

Development and held-out results are presented separately.

Undefined metrics are displayed as N/A.

---

## 20. Testing and Quality Assurance

The project implements automated unit tests, offline integration tests and experimental artifact integrity checks.

### Testing Coverage

| Component | Tested Functionality |
|---|---|
| Data preparation | Document and dataset validation |
| TF-IDF retrieval | Ranking and similarity calculations |
| Semantic embeddings | Token windows and normalisation |
| FAISS | Index and metadata consistency |
| Retrieval metrics | Metric calculation correctness |
| Retrieval optimisation | Selection and freezing |
| Gemini integration | Structured responses, retries and errors |
| RAG prompts | Grounding and response contract |
| RAG pipeline | Execution and checkpoint recovery |
| Generation evaluation | Metrics and review validation |
| Held-out evaluation | Experimental integrity |
| Oracle evaluation | Evidence selection and paired analysis |
| Failure diagnosis | Failure classification |
| Visualisations | Metric consistency and figure integrity |
| Quality assurance | Acceptance checks |
| Interactive application | Artifact loading and inference controls |

The completed implementation targets a cumulative suite of 156 automated tests.

### Quality Assurance Runner

The quality assurance framework performs:

1. Frozen artifact snapshot verification.
2. Dataset split and reviewed label validation.
3. Deep paired diagnosis recomputation.
4. Report table and image export verification.
5. Offline automated test execution.
6. Frozen artifact preservation verification.

The acceptance procedure requires no failed, skipped or erroneous tests.

The final test count and acceptance status are recorded in the locally generated QA report.

### QA Outputs

QA reports are stored under:

`outputs/quality_assurance/step24/`

The output artifacts include:

- qa_report.json
- qa_checks.csv
- pytest_results.xml
- frozen_snapshot.json
- qa_manifest.json
- latest_run.json

A successful software test suite does not imply perfect language model performance.

Observed model failures remain part of the experimental results.

---

## 21. Interactive Streamlit Application

An interactive Streamlit application provides a practical demonstration of the RAG Evaluation Framework.

### Application Pages

| Page | Functionality |
|---|---|
| Evaluation Overview | Overall and category-level performance |
| Question Explorer | Original and oracle response comparison |
| Report Figures | Evaluation figure viewing and downloading |
| RAG Playground | Interactive retrieval and live generation |
| Quality Assurance | Saved test and acceptance reports |

### Evaluation Overview

Displays dynamically loaded original and oracle evaluation metrics, category-level comparisons and failure summaries.

### Question Explorer

Provides individual inspection of all 60 held-out question pairs.

Users can examine:

- Reference answers.
- Original responses.
- Oracle responses.
- Retrieved supporting context.
- Citations.
- Missing information.
- Correctness scores.
- Status classification.
- Reviewer explanations.
- Failure indicators.

### RAG Playground

The playground supports two modes.

**Retrieval Preview**

Retrieves document chunks using the frozen retrieval configuration without making Gemini generation requests.

**Live Gemini Generation**

Generates a structured grounded answer using the existing RAG pipeline.

Live requests require explicit user confirmation.

Reference answers and evaluation annotations are not included in live generation prompts.

### Demonstration Isolation

Interactive responses are separate from the formal held-out experiments.

They are not automatically included in evaluation metrics.

Demonstration API attempt metadata is stored separately under:

`outputs/demo/step25/`

The application is designed for local research demonstration rather than production deployment.

---

## 22. Project Structure

The following structure highlights the primary project directories and implementation files.

```text
rag-evaluation-framework/
│
├── config/
│   ├── settings.yaml
│   ├── retrieval_config.json
│   ├── heldout_protocol.json
│   └── oracle_protocol.json
│
├── data/
│   ├── raw/
│   ├── processed/
│   └── evaluation/
│       ├── question_specs.json
│       ├── questions.jsonl
│       ├── development_questions.jsonl
│       ├── question_review.csv
│       ├── evidence_review.csv
│       └── evaluation_manifest.json
│
├── artifacts/
│
├── src/
│   ├── retrieval/
│   │   ├── tfidf_retriever.py
│   │   ├── semantic_embedder.py
│   │   ├── faiss_retriever.py
│   │   └── retrieval_optimizer.py
│   │
│   ├── generation/
│   │   ├── gemini_client.py
│   │   ├── rag_prompt.py
│   │   └── rag_pipeline.py
│   │
│   └── evaluation/
│       ├── retrieval_metrics.py
│       └── generation_metrics.py
│
├── scripts/
│   ├── build_evaluation_dataset.py
│   ├── build_tfidf_index.py
│   ├── generate_embeddings.py
│   ├── build_faiss_index.py
│   ├── evaluate_retrieval.py
│   ├── compare_retrieval.py
│   ├── optimize_retrieval.py
│   ├── check_gemini_api.py
│   ├── check_rag_prompts.py
│   ├── run_rag.py
│   ├── evaluate_generation.py
│   ├── evaluate_heldout.py
│   ├── resume_heldout.py
│   ├── evaluate_oracle.py
│   ├── diagnose_failures.py
│   ├── create_evaluation_visualisations.py
│   ├── run_quality_assurance.py
│   └── demo_support.py
│
├── notebooks/
│
├── tests/
│
├── outputs/
│   ├── metrics/
│   ├── figures/
│   ├── rag_runs/
│   ├── generation_evaluation/
│   ├── oracle_evaluation/
│   ├── failure_analysis/
│   ├── visualisations/
│   ├── quality_assurance/
│   └── demo/
│
├── streamlit_app.py
├── requirements.txt
├── .env
├── .gitignore
└── README.md
```

The project also contains supporting preparation scripts, intermediate artifacts and exploratory analysis notebooks developed during the earlier implementation stages.

The local .env file is excluded from version control.

---

## 23. Installation and Setup

### Prerequisites

- Python 3.13
- Git
- Python virtual environment
- Installed project dependencies
- Prepared document collection
- Locally available embedding model and retrieval indexes
- Gemini API key for live generation

### Step 1 — Open the Repository

Clone or download the project repository and open its root directory.

### Step 2 — Create a Virtual Environment

For Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

For Linux or macOS:

```bash
python -m venv .venv
source .venv/bin/activate
```

### Step 3 — Install Dependencies

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Step 4 — Configure Gemini

Create a local `.env` file in the project root.

```env
GEMINI_API_KEY=YOUR_GEMINI_API_KEY
GEMINI_MODEL=gemini-3.1-flash-lite
```

The API key must be replaced with a valid Gemini API credential.

The configured model must match the model recorded in `config/settings.yaml`.

Never commit actual API credentials to GitHub.

A Gemini API key is not required for viewing previously saved results.

### Step 5 — Configure the Notebook Kernel

```bash
python -m ipykernel install --user --name rag-evaluation --display-name "RAG Evaluation Framework"
```

Select the project virtual environment when executing Jupyter notebooks.

---

## 24. Quick Start

For the completed repository containing the verified datasets, retrieval indexes and saved experiment artifacts, the recommended starting point is the interactive application.

```bash
python -m streamlit run streamlit_app.py --server.address 127.0.0.1
```

Open:

http://localhost:8501

The saved evaluation dashboard can be inspected without making Gemini requests.

### Run a Retrieval Preview

```bash
python scripts/run_rag.py --question "What does pathlib.Path.read_text() do?" --run-id readtext-preview
```

### Run a Live RAG Query

```bash
python scripts/run_rag.py --question "What does pathlib.Path.read_text() do?" --live --run-id readtext-live
```

Live generation uses the configured Gemini API quota.

Use a new run identifier for each new command-line demonstration.

### Run Automated Tests

```bash
python -m pytest tests/ -v
```

### Run Complete Quality Assurance

```bash
python scripts/run_quality_assurance.py
```

---

## 25. Experimental Reproduction

The following commands document the experimental workflow.

They are intended for a fresh experimental workspace containing the required prepared source documents and configuration.

Do not regenerate or overwrite frozen experiment files in the completed project.

Reproducing a new live experiment may produce different generated responses.

### 25.1 Prepare the Evaluation Dataset

```bash
python scripts/build_evaluation_dataset.py --prepare
```

Review the generated question and evidence annotations.

After human verification:

```bash
python scripts/build_evaluation_dataset.py --finalize --confirm-reviewed
```

### 25.2 Build Retrieval Indexes

```bash
python scripts/build_tfidf_index.py
python scripts/generate_embeddings.py
python scripts/build_faiss_index.py
```

The initial semantic model download may require internet access.

### 25.3 Evaluate Retrieval

```bash
python scripts/evaluate_retrieval.py
python scripts/compare_retrieval.py
```

### 25.4 Optimise Retrieval

```bash
python scripts/optimize_retrieval.py
```

Optimisation must use development questions only.

### 25.5 Validate Gemini Integration

```bash
python scripts/check_gemini_api.py
python scripts/check_rag_prompts.py
```

Optional live validation:

```bash
python scripts/check_gemini_api.py --live
python scripts/check_rag_prompts.py --live
```

### 25.6 Execute Development Evaluation

```bash
python scripts/run_rag.py --development --live --run-id dev-live
python scripts/evaluate_generation.py --prepare --run-id dev-live
```

Complete and verify the generated development review CSV before finalising.

```bash
python scripts/evaluate_generation.py --finalize --run-id dev-live
```

### 25.7 Execute Held-Out Evaluation

```bash
python scripts/evaluate_heldout.py --category fully_answerable --live
python scripts/evaluate_heldout.py --category partially_answerable --live
python scripts/evaluate_heldout.py --category unanswerable --live
python scripts/evaluate_heldout.py --category conflicting --live
```

Prepare the review packets:

```bash
python scripts/evaluate_heldout.py --category fully_answerable --prepare
python scripts/evaluate_heldout.py --category partially_answerable --prepare
python scripts/evaluate_heldout.py --category unanswerable --prepare
python scripts/evaluate_heldout.py --category conflicting --prepare
```

Complete and verify all four review CSV files.

Finalise the evaluations:

```bash
python scripts/evaluate_heldout.py --category fully_answerable --finalize
python scripts/evaluate_heldout.py --category partially_answerable --finalize
python scripts/evaluate_heldout.py --category unanswerable --finalize
python scripts/evaluate_heldout.py --category conflicting --finalize
```

For interrupted held-out experiments, use the checkpoint recovery helper:

```bash
python scripts/resume_heldout.py --category fully_answerable
```

Replace the category as required.

### 25.8 Execute Oracle Evaluation

Prepare and freeze the oracle plan:

```bash
python scripts/evaluate_oracle.py --plan
```

Execute the four oracle conditions:

```bash
python scripts/evaluate_oracle.py --category fully_answerable --live
python scripts/evaluate_oracle.py --category partially_answerable --live
python scripts/evaluate_oracle.py --category unanswerable --live
python scripts/evaluate_oracle.py --category conflicting --live
```

Prepare the oracle review packets:

```bash
python scripts/evaluate_oracle.py --category fully_answerable --prepare
python scripts/evaluate_oracle.py --category partially_answerable --prepare
python scripts/evaluate_oracle.py --category unanswerable --prepare
python scripts/evaluate_oracle.py --category conflicting --prepare
```

Complete and verify all four oracle review CSV files independently.

Finalise the oracle evaluations:

```bash
python scripts/evaluate_oracle.py --category fully_answerable --finalize
python scripts/evaluate_oracle.py --category partially_answerable --finalize
python scripts/evaluate_oracle.py --category unanswerable --finalize
python scripts/evaluate_oracle.py --category conflicting --finalize
```

Generate the paired comparison:

```bash
python scripts/evaluate_oracle.py --compare
```

For interrupted oracle experiments:

```bash
python scripts/evaluate_oracle.py --category fully_answerable --resume
```

### 25.9 Execute Failure Diagnosis

```bash
python scripts/diagnose_failures.py
```

### 25.10 Generate Final Visualisations

```bash
python scripts/create_evaluation_visualisations.py
```

### 25.11 Execute Quality Assurance

```bash
python scripts/run_quality_assurance.py
```

### 25.12 Launch the Demonstration

```bash
python -m streamlit run streamlit_app.py --server.address 127.0.0.1
```

---

## 26. Analysis Notebooks

The analysis notebooks provide reproducible exploratory analysis, component evaluation and experimental visualisation.

| Notebook | Description |
|---|---|
| 04_exploratory_document_analysis.ipynb | Corpus exploration |
| 05_evaluation_dataset_review.ipynb | Evaluation dataset inspection |
| 06_tfidf_baseline_retrieval.ipynb | Lexical retrieval analysis |
| 07_semantic_embedding_generation.ipynb | Semantic embedding analysis |
| 08_faiss_vector_index.ipynb | Vector index analysis |
| 09_retrieval_evaluation_metrics.ipynb | Retrieval evaluation |
| 10_retrieval_method_comparison.ipynb | Retrieval method comparison |
| 11_retrieval_parameter_optimization.ipynb | Retrieval optimisation |
| 12_gemini_api_integration.ipynb | Gemini integration |
| 13_rag_prompt_engineering.ipynb | Grounded prompt evaluation |
| 14_end_to_end_rag_pipeline.ipynb | RAG pipeline analysis |
| 15_generation_evaluation_metrics.ipynb | Generation metric analysis |
| 16_fully_answerable_evaluation.ipynb | Fully answerable evaluation |
| 17_partially_answerable_evaluation.ipynb | Partially answerable evaluation |
| 18_unanswerable_evaluation.ipynb | Abstention evaluation |
| 19_conflicting_information_evaluation.ipynb | Conflict evaluation |
| 20_oracle_context_evaluation.ipynb | Oracle comparison |
| 21_failure_diagnosis.ipynb | Failure diagnosis |
| 22_evaluation_visualisations.ipynb | Consolidated visualisations |
| 23_testing_quality_assurance.ipynb | Quality assurance analysis |

The listed notebooks supplement the initial document preparation notebooks.

Analysis notebooks should be executed using their corresponding prepared artifacts and the project virtual environment.

---

## 27. Generated Experimental Artifacts

### Retrieval Evaluation

`outputs/metrics/`

Contains retrieval comparison results, optimisation results, evaluation summaries and associated manifests.

### Original and Oracle Generation Records

`outputs/rag_runs/`

Contains:

- Original held-out generation records.
- Oracle generation records.
- Development generation records.
- Response summaries.
- Experiment manifests.

### Reviewed Generation Evaluation

`outputs/generation_evaluation/`

Contains:

- Review packets.
- Completed review CSV files.
- Question-level evaluation metrics.
- Category-level summaries.
- Claim-level audits.
- Evaluation manifests.

### Oracle Comparison

`outputs/oracle_evaluation/`

Contains:

- oracle_paired_comparison.csv
- oracle_summary.csv
- oracle_metrics_manifest.json

### Failure Diagnosis

`outputs/failure_analysis/step22/`

Contains:

- failure_per_question.csv
- failure_by_condition.csv
- failure_summary.csv
- failure_diagnosis_counts.csv
- failure_evidence_groups.csv
- failure_case_audit.jsonl
- failure_analysis_manifest.json

### Final Visualisations

`outputs/visualisations/step23/`

Contains:

- 11 PNG figures.
- 11 SVG figures.
- figure_index.csv
- report_generation_summary.csv
- report_failure_summary.csv
- report_status_confusion.csv
- report_paired_diagnosis.csv
- visualisation_manifest.json

### Quality Assurance

`outputs/quality_assurance/step24/`

Contains automated test execution reports, acceptance results and integrity manifests.

---

## 28. Research Findings

The evaluation identifies several important findings.

### Retrieval Quality Influences Generation Performance

The original RAG system achieved 95.00% mean answer correctness.

Providing complete oracle evidence increased correctness to 100.00%.

All four original substantive answer failures were recovered.

### Correctness and Faithfulness Are Different

Some generated answers contained factually correct information that was not established by the retrieved context.

Therefore, factual correctness alone is insufficient to assess grounded generation reliability.

### Abstention Is an Important Reliability Mechanism

The original system correctly abstained on all 15 unanswerable questions.

However, two answerable questions also received full abstentions because the required evidence was not retrieved.

Both over-abstentions were resolved under oracle context.

### Conflict Classification Remains Challenging

Original conflict classification accuracy was 53.33%.

Oracle conflict classification accuracy improved to 66.67%.

Five status errors remained even when the substantive comparisons were correct.

This demonstrates the importance of evaluating structured response behaviour independently of answer content.

### More Context Does Not Necessarily Improve Performance

The original system supplied 496 chunks across the held-out evaluation.

The oracle supplied 63 carefully selected chunks while achieving higher correctness.

This illustrates the potential value of improved evidence selection.

The result does not establish that smaller contexts universally produce better answers.

### Citation Validity Does Not Guarantee Citation Accuracy

A citation can reference an existing source identifier while failing to support the associated factual information.

Substantive citation assessment is therefore necessary.

---

## 29. Limitations

The project has the following limitations:

- The knowledge base is restricted to selected Python standard library documentation.
- The evaluation dataset contains 60 held-out questions.
- Development optimisation uses only 12 questions.
- Only one primary language model is evaluated.
- Semantic review depends on reviewer judgment.
- AI-assisted annotations require human verification.
- Inter-reviewer agreement is not established.
- Oracle evidence selection uses reviewed ground-truth information.
- Original and oracle context budgets are not necessarily identical.
- Complete annotated evidence coverage does not guarantee complete evidence interpretation.
- One recorded response per question does not establish repeated-run stability.
- Generation results may vary across API model versions and execution dates.
- The absence of observed hallucinations does not guarantee universal hallucination resistance.
- Artifact checksums establish consistency rather than external source authenticity.
- The Streamlit application is a research demonstration and not a production-secured deployment.

The reported results should be interpreted within the scope of the evaluated document collection and experimental methodology.

---

## 30. Future Improvements

Potential extensions include:

### Retrieval Improvements

- Version-aware metadata filtering.
- Cross-encoder reranking.
- Improved hybrid retrieval strategies.
- Adjacent-chunk evidence expansion.
- Query decomposition for multi-part questions.
- Adaptive retrieval depth selection.
- Relevance-aware context filtering.

### Generation Improvements

- Explicit response classification decision rules.
- Improved handling of conflicting information.
- Claim-level grounding verification.
- Citation entailment validation.
- Structured self-verification before response submission.

### Evaluation Improvements

- Larger independent held-out datasets.
- Multiple language models.
- Additional embedding models.
- Multiple independent human reviewers.
- Inter-reviewer agreement measurement.
- Repeated-run reliability evaluation.
- Confidence interval estimation.
- Latency and cost-effectiveness analysis.

### Application Improvements

- Production authentication.
- User session management.
- Deployment monitoring.
- Secure API credential management.
- Improved interactive evidence inspection.

Future parameter optimisation should use development data and a new independent held-out dataset.

The existing held-out results must remain unchanged.

---

## 31. Learning Outcomes

This project provided practical experience in:

- Retrieval-Augmented Generation architecture.
- Document preparation and knowledge base construction.
- Information retrieval evaluation.
- Lexical and semantic search.
- Vector embedding generation.
- FAISS similarity search.
- Retrieval parameter optimisation.
- Large language model API integration.
- Structured prompt engineering.
- Grounded generation.
- Hallucination and faithfulness evaluation.
- Citation quality assessment.
- Experimental design.
- Development and held-out dataset separation.
- Oracle-context evaluation.
- Failure diagnosis.
- Reproducible data science workflows.
- Automated software testing.
- Interactive dashboard development.
- Technical documentation.

---

## 32. Project Status

| Project Component | Status |
|---|---|
| Document preparation | Completed |
| Exploratory document analysis | Completed |
| Ground-truth dataset | Completed |
| TF-IDF retrieval | Completed |
| Semantic embeddings | Completed |
| FAISS vector index | Completed |
| Retrieval evaluation | Completed |
| Retrieval method comparison | Completed |
| Retrieval optimisation | Completed |
| Gemini integration | Completed |
| Grounded prompt engineering | Completed |
| End-to-end RAG pipeline | Completed |
| Generation evaluation framework | Completed |
| Fully answerable evaluation | Completed |
| Partially answerable evaluation | Completed |
| Unanswerable evaluation | Completed |
| Conflicting information evaluation | Completed |
| Oracle context evaluation | Completed |
| Failure diagnosis | Completed |
| Evaluation visualisations | Completed |
| Testing and quality assurance | Completed |
| Interactive demonstration | Completed |
| Final README documentation | Completed |
| Final evaluation report | Pending |

The core implementation, experimental evaluation and interactive demonstration are complete.

The remaining project stage is preparation of the final evaluation report.

---

## 33. References and Resources

1. Python Software Foundation. Python 3.11 Documentation.  
   https://docs.python.org/3.11/

2. Python Software Foundation. Python 3.14 Documentation.  
   https://docs.python.org/3.14/

3. Lewis, P., et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.  
   https://arxiv.org/abs/2005.11401

4. Reimers, N., and Gurevych, I. (2019). Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks.  
   https://arxiv.org/abs/1908.10084

5. Cormack, G. V., Clarke, C. L. A., and Buttcher, S. (2009). Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods.

6. Sentence Transformers Documentation.  
   https://www.sbert.net/

7. FAISS Documentation.  
   https://faiss.ai/

8. Scikit-learn Documentation.  
   https://scikit-learn.org/

9. Google Gemini API Documentation.  
   https://ai.google.dev/gemini-api/docs

10. Pydantic Documentation.  
    https://docs.pydantic.dev/

11. Streamlit Documentation.  
    https://docs.streamlit.io/

12. Pytest Documentation.  
    https://docs.pytest.org/

---

## 34. Acknowledgements

This project was developed as an individual Data Science internship assignment at Gamage Recruiters.

The project uses publicly available Python documentation and open-source software libraries to investigate the reliability and evaluation of Retrieval-Augmented Generation systems.

AI-assisted development and semantic evaluation annotations were used as supporting tools throughout the implementation.

The project maintains explicit review requirements, reproducible evaluation procedures and documented experimental limitations.

---

## Conclusion

The RAG Evaluation Framework provides a systematic approach to evaluating information retrieval, grounded answer generation, hallucination prevention, citation quality and response classification.

The original system achieved 95.00% mean answer correctness and 100.00% abstention recall on the held-out evaluation.

Oracle-context evaluation improved substantive correctness to 100.00% and eliminated observed unsupported claims and over-abstentions.

However, persistent conflict classification errors demonstrate that sufficient supporting evidence alone does not guarantee complete structured response reliability.

The completed framework provides a reproducible foundation for investigating RAG system behaviour, diagnosing component limitations and evaluating future improvements.