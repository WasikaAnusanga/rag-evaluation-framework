"""Step 12: development-only parameter grid and reusable frozen retrieval."""
import hashlib
import json
import math
from pathlib import Path
from collections import Counter

from src.evaluation.retrieval_metrics import evaluate_query, macro_average, METRIC_COLUMNS

DEPTH = 10
KS = (1, 3, 5, 10)
METHODS = ('tfidf', 'semantic_faiss', 'hybrid_rrf')
CATEGORIES = ('fully_answerable', 'partially_answerable', 'unanswerable', 'conflicting')
ARTIFACTS = (
    'data/processed/document_chunks.jsonl', 'data/processed/chunk_manifest.json',
    'artifacts/indexes/tfidf_index.joblib', 'artifacts/indexes/tfidf_index_manifest.json',
    'artifacts/indexes/semantic_faiss.index', 'artifacts/indexes/semantic_faiss_manifest.json',
    'artifacts/embeddings/document_embeddings.npy', 'artifacts/embeddings/embedding_rows.jsonl',
    'artifacts/embeddings/embedding_manifest.json',
)
CONFIG_PATH = 'config/retrieval_config.json'


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines() if line.strip()]


def artifact_hashes(root):
    return {name: sha256(Path(root)/name) for name in ARTIFACTS}


def parameter_grid():
    """12 method/filter variants x 4 requested K values = 48 trials."""
    variants = []
    for method, thresholds in [('tfidf', (None, .05, .10)), ('semantic_faiss', (None, .25, .40))]:
        for i, threshold in enumerate(thresholds):
            variants.append(dict(method=method, variant_id=f'{method}_f{i}',
                tfidf_min_score=threshold if method=='tfidf' else None,
                semantic_min_score=threshold if method=='semantic_faiss' else None, rrf_constant=None))
    for constant in (10, 60):
        for i, (lex, sem) in enumerate(((None, None), (.05, .25), (.10, .40))):
            variants.append(dict(method='hybrid_rrf', variant_id=f'hybrid_rrf_c{constant}_f{i}',
                tfidf_min_score=lex, semantic_min_score=sem, rrf_constant=constant))
    return [dict(v, candidate_depth=DEPTH, top_k=k, config_id=f'{v["variant_id"]}_k{k}') for v in variants for k in KS]


def validate_config(config):
    fields = ('method','variant_id','tfidf_min_score','semantic_min_score','rrf_constant','candidate_depth','top_k','config_id')
    if not isinstance(config,dict) or set(config) != set(fields):
        raise ValueError('Unexpected retrieval configuration fields.')
    if config not in parameter_grid():
        raise ValueError('Configuration not in the predefined development grid.')


def filter_hits(hits, min_score):
    """Apply the method-specific score threshold; retain original rank information."""
    if min_score is not None and (not math.isfinite(min_score) or not -1 <= min_score <= 1):
        raise ValueError('Invalid similarity threshold.')
    seen = set()
    previous = float('inf')
    retained = []
    for rank, hit in enumerate(hits, 1):
        cid = hit['chunk_id']
        score = hit['score']
        if cid in seen or hit['rank'] != rank or not math.isfinite(score) or not -1 <= score <= 1 or score > previous:
            raise ValueError('Malformed source retrieval ranking.')
        seen.add(cid)
        previous = score
        if min_score is None or score >= min_score:
            retained.append(dict(hit))
    return retained


def reciprocal_rank_fusion(lexical, semantic, constant, corpus_order):
    """Equal-weight RRF over filtered lists, using the original one-based ranks."""
    if type(constant) is not int or constant < 1:
        raise ValueError('RRF constant must be a positive integer.')
    fused = {}
    for method, hits in [('tfidf', lexical), ('semantic_faiss', semantic)]:
        seen = set()
        for h in hits:
            cid = h['chunk_id']
            if cid in seen or cid not in corpus_order or type(h['rank']) is not int or h['rank'] < 1:
                raise ValueError('Invalid RRF candidate.')
            seen.add(cid)
            row = fused.setdefault(cid, dict(h, score=0.0, source_ranks={}, source_scores={}))
            row['score'] += 1.0/(constant+h['rank'])
            row['source_ranks'][method] = h['rank']
            row['source_scores'][method] = h['score']
    ordered = sorted(fused.values(), key=lambda h: (-h['score'], corpus_order[h['chunk_id']]))
    return [dict(h, rank=i, score_type='rrf') for i,h in enumerate(ordered,1)]


def apply_configuration(config, lexical, semantic, corpus_order):
    validate_config(config)
    depth = config['candidate_depth']
    method = config['method']
    if method in ('tfidf','hybrid_rrf'):
        lex = filter_hits(lexical[:depth], config['tfidf_min_score'])
    if method in ('semantic_faiss','hybrid_rrf'):
        sem = filter_hits(semantic[:depth], config['semantic_min_score'])
    if method == 'hybrid_rrf':
        return reciprocal_rank_fusion(lex, sem, config['rrf_constant'], corpus_order)[:config['top_k']]
    chosen = lex if method=='tfidf' else sem
    return [dict(h, rank=i, score_type='cosine', source_ranks={method:h['rank']},
                 source_scores={method:h['score']}) for i,h in enumerate(chosen[:config['top_k']],1)]


def select_configuration(summaries):
    """Lexicographic selection: coverage, complete, precision, exposure, K, words, simplicity."""
    if not summaries:
        raise ValueError('No configurations to select.')
    def key(r):
        # Round only for selection to avoid floating-point noise in ties.
        nums = [r[m] for m in ('evidence_coverage_at_k','complete_evidence_at_k','precision_at_k',
                              'no_answer_context_return_rate','mean_context_words')]
        if any(v is None or not math.isfinite(v) for v in nums):
            raise ValueError('Missing selection metric.')
        coverage, complete, precision, exposure, words = map(lambda x:round(x,12), nums)
        return (-coverage,-complete,-precision,exposure,r['top_k'],words,
                int(r['method']=='hybrid_rrf'),r['config_id'])
    return min(summaries,key=key)


def optimise(questions, rankings, chunks):
    if (len(questions)!=12 or len({q['question_id'] for q in questions})!=12 or
        Counter(q['category'] for q in questions)!={c:3 for c in CATEGORIES} or
        any(q['split']!='dev' or q['label_status']!='reviewed' for q in questions)):
        raise ValueError('Only 12 balanced reviewed development questions are allowed.')
    order = {c['chunk_id']:i for i,c in enumerate(chunks)}
    if not order or len(order)!=len(chunks):
        raise ValueError('Empty or duplicate corpus.')
    qids = {q['question_id'] for q in questions}
    if set(rankings)!= {'tfidf','semantic_faiss'} or any(set(r)!=qids for r in rankings.values()):
        raise ValueError('Incomplete development rankings.')
    grid = parameter_grid()
    detail, summary = [], []
    for cfg in grid:
        rows = []
        for q in questions:
            qid = q['question_id']
            hits = apply_configuration(cfg,rankings['tfidf'][qid],rankings['semantic_faiss'][qid],order)
            row = dict(cfg, split='dev', **evaluate_query(q,hits,cfg['top_k']),
                       context_words=sum(len(h['text'].split()) for h in hits))
            rows.append(row)
        detail.extend(rows)
        for cat in ('overall', *CATEGORIES):
            subset = [r for r in rows if cat=='overall' or r['category']==cat]
            summary.append(dict(cfg, split='dev',category=cat,n_questions=len(subset),
                n_answerable=sum(r['has_answer'] for r in subset),
                **{m:macro_average(subset,m) for m in METRIC_COLUMNS},
                no_answer_context_return_rate=macro_average(subset,'no_answer_context_returned'),
                mean_context_words=macro_average(subset,'context_words'),
                mean_returned_chunks=macro_average(subset,'returned_chunks')))
    best = select_configuration([r for r in summary if r['category']=='overall'])
    chosen = next(c for c in grid if c['config_id']==best['config_id'])
    return detail, summary, chosen, best


def load_retrievers(root, methods=('tfidf','semantic_faiss')):
    """Load locally built, integrity-checked indexes only."""
    root = Path(root)
    source = root/ARTIFACTS[0]
    h = sha256(source)
    chunks = read_jsonl(source)
    cm = read_json(root/ARTIFACTS[1])
    if cm['chunks_sha256']!=h or cm['total_chunks']!=len(chunks):
        raise ValueError('Corpus mismatch.')
    loaded = {}
    if 'tfidf' in methods:
        from src.retrieval.tfidf_retriever import TfidfRetriever
        m = read_json(root/ARTIFACTS[3])
        if m['index_sha256']!=sha256(root/ARTIFACTS[2]) or m['source_sha256']!=h:
            raise ValueError('TF-IDF index integrity mismatch.')
        loaded['tfidf'] = TfidfRetriever.load(root/ARTIFACTS[2],h)
        if loaded['tfidf'].chunks!=chunks:
            raise ValueError('TF-IDF rows differ from the original corpus.')
    if 'semantic_faiss' in methods:
        from src.retrieval.faiss_retriever import FaissRetriever
        loaded['semantic_faiss'] = FaissRetriever.load(root)
        if loaded['semantic_faiss'].chunks!=chunks:
            raise ValueError('FAISS rows differ from the original corpus.')
    return loaded, chunks


class OptimizedRetriever:
    """Runtime retrieval using the selected Step 12 configuration, never the labels."""
    def __init__(self, config, retrievers, chunks):
        validate_config(config)
        self.config = dict(config)
        self.retrievers = retrievers
        self.corpus_order = {c['chunk_id']:i for i,c in enumerate(chunks)}
        if not self.corpus_order or len(self.corpus_order)!=len(chunks):
            raise ValueError('Invalid corpus.')

    @classmethod
    def load(cls, root):
        root = Path(root)
        frozen = read_json(root/CONFIG_PATH)
        manifest = read_json(root/'outputs/metrics/retrieval_optimization_manifest.json')
        if manifest['frozen_config_sha256']!=sha256(root/CONFIG_PATH) or manifest['final_test_loaded'] is not False:
            raise ValueError('Frozen retrieval configuration checksum mismatch.')
        if frozen['format_version']!=1 or frozen['selection_split']!='dev' or frozen['final_test_loaded'] is not False:
            raise ValueError('Invalid frozen retrieval configuration.')
        config = frozen['selected_configuration']
        validate_config(config)
        if artifact_hashes(root)!=frozen['artifact_hashes']:
            raise ValueError('Frozen index or corpus artifacts changed; investigate before evaluation.')
        methods = ('tfidf','semantic_faiss') if config['method']=='hybrid_rrf' else (config['method'],)
        retrievers,chunks = load_retrievers(root,methods)
        return cls(config,retrievers,chunks)

    def search(self, query, top_k=None):
        if not isinstance(query,str) or not query.strip():
            raise ValueError('Query must be non-empty text.')
        if top_k is not None and top_k!=self.config['top_k']:
            raise ValueError('Frozen top_k cannot be overridden.')
        depth = self.config['candidate_depth']
        lex = self.retrievers['tfidf'].search(query,top_k=depth) if self.config['method'] in ('tfidf','hybrid_rrf') else []
        sem = self.retrievers['semantic_faiss'].search(query,top_k=depth) if self.config['method'] in ('semantic_faiss','hybrid_rrf') else []
        return apply_configuration(self.config,lex,sem,self.corpus_order)
