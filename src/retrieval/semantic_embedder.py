"""MiniLM embeddings with explicit token windows and one vector per source chunk."""
import hashlib
import json
from pathlib import Path

import numpy as np

MODEL_ID = 'sentence-transformers/all-MiniLM-L6-v2'


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_jsonl(path):
    with Path(path).open(encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


def token_windows(token_ids, capacity, overlap=32):
    """Half-open windows; weights count newly covered tokens (not overlap)."""
    if type(capacity) is not int or type(overlap) is not int or not 0 <= overlap < capacity:
        raise ValueError('Require integer capacity > overlap >= 0.')
    if not token_ids:
        raise ValueError('No content tokens.')
    windows = []
    start = previous_end = 0
    while start < len(token_ids):
        end = min(start + capacity, len(token_ids))
        windows.append((start, end, end - previous_end))
        if end == len(token_ids):
            break
        previous_end = end
        start = end - overlap
    return windows


def normalize_rows(matrix):
    matrix = np.asarray(matrix, dtype=np.float32)
    if matrix.ndim != 2 or not np.isfinite(matrix).all():
        raise ValueError('Expected a finite two-dimensional matrix.')
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    if np.any(norms <= 1e-12) or not np.isfinite(norms).all():
        raise ValueError('Invalid or zero embedding norm.')
    return np.ascontiguousarray(matrix / norms, dtype=np.float32)


def aggregate_windows(vectors, weights):
    vectors = normalize_rows(vectors)
    weights = np.asarray(weights, dtype=np.float32)
    if weights.shape != (len(vectors),) or not np.isfinite(weights).all() or np.any(weights <= 0):
        raise ValueError('Invalid window weights.')
    return normalize_rows(np.average(vectors, axis=0, weights=weights)[None, :])[0]


class SemanticEmbedder:
    """The specific MiniLM model, using its native pooling over exact token IDs."""
    def __init__(self, model_name=MODEL_ID, revision=None, device='cpu', overlap=32, model=None):
        if model_name != MODEL_ID:
            raise ValueError('This implementation is validated by design only for all-MiniLM-L6-v2.')
        if model is None:
            from sentence_transformers import SentenceTransformer
            model = SentenceTransformer(model_name, revision=revision, device=device, trust_remote_code=False)
        self.model = model
        self.model.eval()
        self.tokenizer = model.tokenizer
        self.model_name = model_name
        self.revision = revision
        self.device = device
        self.max_seq_length = int(model.max_seq_length)
        # Sentence Transformers renamed this method in newer releases.
        dimension_fn = getattr(model, 'get_embedding_dimension', None)
        if not callable(dimension_fn):
            dimension_fn = model.get_sentence_embedding_dimension
        self.dimension = int(dimension_fn())
        self.special_tokens = self.tokenizer.num_special_tokens_to_add(pair=False)
        # MiniLM uses BERT single-sequence formatting: [CLS] tokens [SEP].
        # Construct inputs directly to support both Transformers 4 and 5.
        self.cls_id = self.tokenizer.cls_token_id
        self.sep_id = self.tokenizer.sep_token_id
        self.pad_id = self.tokenizer.pad_token_id
        if self.special_tokens != 2 or any(x is None for x in (self.cls_id, self.sep_id, self.pad_id)):
            raise ValueError('Unexpected MiniLM special-token configuration.')
        if self.tokenizer.padding_side != 'right':
            raise ValueError('This MiniLM implementation requires right padding.')
        self.capacity = self.max_seq_length - self.special_tokens
        self.overlap = overlap
        if not 0 <= overlap < self.capacity:
            raise ValueError('Invalid token overlap for this model.')

    def _forward_windows(self, windows):
        import torch
        # Build BERT inputs directly from the original token IDs. The
        # prepare_for_model() API is not available on all v5 tokenizers.
        # Do not decode/re-tokenize or truncate any source tokens.
        sequences = [[self.cls_id, *ids, self.sep_id] for ids in windows]
        width = max(map(len, sequences))
        if width > self.max_seq_length:
            raise ValueError('Token window exceeds model limit.')
        batch = {
            'input_ids': torch.tensor(
                [seq + [self.pad_id] * (width - len(seq)) for seq in sequences],
                dtype=torch.long, device=self.device),
            'attention_mask': torch.tensor(
                [[1] * len(seq) + [0] * (width - len(seq)) for seq in sequences],
                dtype=torch.long, device=self.device),
            'token_type_ids': torch.zeros((len(sequences), width), dtype=torch.long, device=self.device),
        }
        with torch.inference_mode():
            vectors = self.model(batch)['sentence_embedding'].detach().cpu().numpy()
        if vectors.shape != (len(windows), self.dimension):
            raise ValueError('Unexpected embedding dimensions.')
        return normalize_rows(vectors)

    def embed_texts(self, texts, batch_size=32, progress=False):
        """Return (float32 matrix, per-input token audit), preserving input order."""
        texts = list(texts)
        if not texts or any(not isinstance(t, str) or not t.strip() for t in texts):
            raise ValueError('Expected non-empty text inputs.')
        if type(batch_size) is not int or batch_size < 1:
            raise ValueError('batch_size must be a positive integer.')
        results, audit = [], []
        # Limit memory for the intermediate windows. Each group contains at
        # most batch_size source texts, with model batches also capped.
        groups = range(0, len(texts), batch_size)
        if progress:
            from tqdm.auto import tqdm
            groups = tqdm(groups, total=(len(texts)+batch_size-1)//batch_size, desc='Embedding chunks')
        for base in groups:
            source = texts[base:base+batch_size]
            ids_batch = self.tokenizer(source, add_special_tokens=False, truncation=False,
                padding=False, return_attention_mask=False, return_token_type_ids=False, verbose=False)['input_ids']
            windows, groups_meta = [], []
            for ids in ids_batch:
                spans = token_windows(ids, self.capacity, self.overlap)
                offset = len(windows)
                windows.extend(ids[start:end] for start,end,_ in spans)
                groups_meta.append((offset, len(windows), spans, len(ids)))
            embedded = np.concatenate([self._forward_windows(windows[i:i+batch_size])
                                       for i in range(0,len(windows),batch_size)], axis=0)
            for first,last,spans,n in groups_meta:
                weights = [w for _,_,w in spans]
                if sum(weights) != n:
                    raise ValueError('Token coverage accounting failed.')
                results.append(aggregate_windows(embedded[first:last], weights))
                audit.append({'content_tokens':n, 'original_input_tokens':n+self.special_tokens,
                    'window_count':len(spans), 'max_window_tokens':max(e-s for s,e,_ in spans)+self.special_tokens,
                    'covered_content_tokens':sum(weights), 'would_truncate':len(spans)>1,
                    'token_coverage':1.0, 'window_spans':[{'start':s,'end':e,'weight':w} for s,e,w in spans]})
        return normalize_rows(np.stack(results)), audit

    def embed_query(self, query):
        return self.embed_texts([query])[0][0]


def load_embedding_artifacts(root):
    """Validate persisted embeddings and row alignment; reusable in Step 9."""
    root = Path(root)
    directory = root / 'artifacts/embeddings'
    source = root / 'data/processed/document_chunks.jsonl'
    manifest = json.loads((directory / 'embedding_manifest.json').read_text(encoding='utf-8'))
    chunk_manifest = json.loads((source.parent / 'chunk_manifest.json').read_text(encoding='utf-8'))
    if manifest['source_chunks_sha256'] != sha256(source) or chunk_manifest['chunks_sha256'] != manifest['source_chunks_sha256']:
        raise ValueError('Source chunk checksum mismatch. Rebuild embeddings.')
    for name,key in [('document_embeddings.npy','embeddings_sha256'),('embedding_rows.jsonl','rows_sha256')]:
        if sha256(directory/name) != manifest[key]:
            raise ValueError(f'Artifact checksum mismatch: {name}')
    vectors = np.load(directory/'document_embeddings.npy', allow_pickle=False)
    rows = read_jsonl(directory/'embedding_rows.jsonl')
    chunks = read_jsonl(source)
    if vectors.shape != (len(chunks), manifest['embedding_dimension']) or len(rows) != len(chunks) or len(rows) != manifest['total_chunks']:
        raise ValueError('Embedding count or dimension mismatch.')
    if vectors.dtype != np.float32 or not np.isfinite(vectors).all() or not np.allclose(np.linalg.norm(vectors,axis=1),1,atol=1e-5):
        raise ValueError('Invalid normalized float32 embeddings.')
    ids = [c['chunk_id'] for c in chunks]
    if len(set(ids)) != len(ids) or [r['chunk_id'] for r in rows] != ids or [r['row_index'] for r in rows] != list(range(len(chunks))):
        raise ValueError('Embedding rows do not align with chunks.')
    for row in rows:
        spans=row['window_spans']; n=row['content_tokens']; previous=0
        if not spans or spans[0]['start'] != 0 or spans[-1]['end'] != n:
            raise ValueError('Invalid token window endpoints.')
        for span in spans:
            start,end,weight=span['start'],span['end'],span['weight']
            if not 0 <= start <= previous < end <= n or weight != end-previous or end-start+manifest['special_tokens']>manifest['max_seq_length']:
                raise ValueError('Incomplete or invalid token coverage.')
            previous=end
        if row['covered_content_tokens'] != n or row['token_coverage'] != 1 or row['window_count'] != len(spans) or row['max_window_tokens'] != max(s['end']-s['start'] for s in spans)+manifest['special_tokens']:
            raise ValueError('Token audit mismatch.')
    return vectors, rows, chunks, manifest
