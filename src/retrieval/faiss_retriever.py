"""Exact cosine retrieval over Step 8 embeddings. Only load locally built indexes."""
import json
import re
from pathlib import Path
from time import perf_counter

import numpy as np
from src.retrieval.semantic_embedder import (
    MODEL_ID, SemanticEmbedder, load_embedding_artifacts, normalize_rows, sha256,
)


def _faiss():
    import faiss
    return faiss


def _validate_k(top_k):
    if type(top_k) is not int or top_k < 1:
        raise ValueError('top_k must be a positive integer.')


class FaissRetriever:
    """One index row per original chunk, with deterministic ranking."""
    def __init__(self, vectors, chunks, embedding_manifest=None, embedder=None):
        vectors = np.asarray(vectors)
        self.chunks = list(chunks)
        if vectors.ndim != 2 or not len(self.chunks) or vectors.shape[0] != len(self.chunks) or not vectors.shape[1]:
            raise ValueError('Invalid vector or chunk dimensions.')
        if len({c['chunk_id'] for c in self.chunks}) != len(self.chunks):
            raise ValueError('Duplicate chunk IDs.')
        if vectors.dtype != np.float32 or not np.isfinite(vectors).all() or not np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5, rtol=0):
            raise ValueError('Expected normalized finite float32 document vectors.')
        self.dimension = vectors.shape[1]
        self.embedding_manifest = embedding_manifest or {}
        self.embedder = embedder
        self.index = _faiss().IndexFlatIP(self.dimension)
        self.index.add(np.ascontiguousarray(vectors))

    def search_vector(self, vector, top_k=5):
        _validate_k(top_k)
        vector = np.asarray(vector, dtype=np.float32)
        if vector.shape != (self.dimension,):
            raise ValueError('Query embedding dimension mismatch.')
        q = normalize_rows(vector[None, :])
        # Request all scores for this small corpus to resolve ties even at K.
        scores, indices = self.index.search(q, self.index.ntotal)
        scores, indices = scores[0], indices[0]
        if not np.isfinite(scores).all() or set(indices.tolist()) != set(range(len(self.chunks))):
            raise ValueError('Unexpected FAISS search results.')
        order = np.lexsort((indices, -scores))[:top_k]
        return [dict(self.chunks[int(indices[i])], rank=rank,
                     score=float(np.clip(scores[i], -1, 1)))
                for rank, i in enumerate(order, 1)]

    def get_embedder(self):
        if self.embedder is None:
            m = self.embedding_manifest
            self.embedder = SemanticEmbedder(m['model_name'], m['model_revision'], device='cpu', overlap=m['window_overlap_tokens'])
            e = self.embedder
            if (e.dimension != self.dimension or e.max_seq_length != m['max_seq_length']
                    or e.special_tokens != m['special_tokens'] or e.capacity != m['content_token_capacity']):
                self.embedder = None
                raise ValueError('Query model configuration differs from Step 8.')
        return self.embedder

    def search_with_timing(self, query, top_k=5):
        _validate_k(top_k)
        if not isinstance(query, str) or not query.strip():
            raise ValueError('Query must be non-empty text.')
        embedder = self.get_embedder()  # exclude model loading from query timing
        start = perf_counter()
        vector = embedder.embed_query(query)
        middle = perf_counter()
        hits = self.search_vector(vector, top_k)
        end = perf_counter()
        return hits, {'embedding_ms': (middle-start)*1000,
                      'search_ms': (end-middle)*1000, 'latency_ms': (end-start)*1000}

    def search(self, query, top_k=5):
        return self.search_with_timing(query, top_k)[0]

    @classmethod
    def load(cls, root, embedder=None):
        """Validate hashes before native deserialization, then verify stored rows."""
        root = Path(root)
        vectors, rows, chunks, emb = load_embedding_artifacts(root)
        directory = root / 'artifacts/indexes'
        path = directory / 'semantic_faiss.index'
        m = json.loads((directory / 'semantic_faiss_manifest.json').read_text(encoding='utf-8'))
        if (m['format_version'] != 1 or m['index_type'] != 'IndexFlatIP'
                or m['embedding_manifest_sha256'] != sha256(root/'artifacts/embeddings/embedding_manifest.json')
                or m['source_chunks_sha256'] != emb['source_chunks_sha256']
                or m['embeddings_sha256'] != emb['embeddings_sha256']
                or m['rows_sha256'] != emb['rows_sha256']
                or m['model_name'] != emb['model_name'] or m['model_revision'] != emb['model_revision']
                or m['total_chunks'] != len(chunks) or m['embedding_dimension'] != vectors.shape[1]
                or m['index_sha256'] != sha256(path)):
            raise ValueError('FAISS index or source artifacts changed. Rebuild the index.')
        faiss = _faiss()
        index = faiss.read_index(str(path))
        if not isinstance(index, faiss.IndexFlatIP) or index.metric_type != faiss.METRIC_INNER_PRODUCT or index.d != vectors.shape[1] or index.ntotal != len(chunks):
            raise ValueError('Unexpected FAISS index type, metric or dimensions.')
        if not np.array_equal(index.reconstruct_n(0, index.ntotal), vectors):
            raise ValueError('FAISS rows do not match original embeddings.')
        obj = cls.__new__(cls)
        obj.chunks, obj.dimension, obj.index = chunks, index.d, index
        obj.embedding_manifest, obj.embedder = emb, embedder
        return obj


def build_faiss_index(root):
    root = Path(root)
    vectors, rows, chunks, emb = load_embedding_artifacts(root)
    if (emb['model_name'] != MODEL_ID or not re.fullmatch(r'[0-9a-f]{40}', emb['model_revision'])
            or vectors.shape[1] != 384 or not emb['normalized'] or not emb['all_tokens_covered']):
        raise ValueError('Unexpected Step 8 embedding configuration.')
    start = perf_counter()
    retriever = FaissRetriever(vectors, chunks, emb)
    elapsed = perf_counter() - start
    directory = root/'artifacts/indexes'
    directory.mkdir(parents=True, exist_ok=True)
    path = directory/'semantic_faiss.index'
    faiss = _faiss()
    faiss.write_index(retriever.index, str(path))
    m = {'format_version': 1, 'method': 'semantic_faiss', 'index_type': 'IndexFlatIP',
         'metric': 'cosine_via_normalized_inner_product', 'faiss_version': getattr(faiss, '__version__', 'unknown'),
         'embedding_dimension': vectors.shape[1], 'total_chunks': len(chunks),
         'total_documents': len({c['document_id'] for c in chunks}),
         'model_name': emb['model_name'], 'model_revision': emb['model_revision'],
         'source_chunks_sha256': emb['source_chunks_sha256'], 'embeddings_sha256': emb['embeddings_sha256'],
         'rows_sha256': emb['rows_sha256'], 'embedding_manifest_sha256': sha256(root/'artifacts/embeddings/embedding_manifest.json'),
         'index_sha256': sha256(path), 'index_size_bytes': path.stat().st_size,
         'build_seconds': elapsed, 'tie_break': 'corpus_order', 'score_threshold': None,
         'roundtrip_verified': False}
    mp = directory/'semantic_faiss_manifest.json'
    mp.write_text(json.dumps(m, indent=2)+'\n', encoding='utf-8')
    loaded = FaissRetriever.load(root)
    # Exact search sanity check against independent NumPy inner products.
    for i in sorted({0, len(chunks)//2, len(chunks)-1}):
        q = normalize_rows(vectors[i:i+1])[0]
        expected = vectors @ q
        hits = loaded.search_vector(q, top_k=min(10,len(chunks)))
        lookup = {c['chunk_id']: j for j,c in enumerate(chunks)}
        actual = np.array([h['score'] for h in hits])
        if not np.allclose(actual, np.clip(expected[[lookup[h['chunk_id']] for h in hits]],-1,1), atol=2e-6):
            raise ValueError('FAISS cosine scores disagree with NumPy.')
        if not np.allclose(actual, np.clip(np.sort(expected)[::-1][:len(hits)],-1,1), atol=2e-6):
            raise ValueError('FAISS top-K scores disagree with NumPy.')
    m['roundtrip_verified'] = True
    mp.write_text(json.dumps(m, indent=2)+'\n', encoding='utf-8')
    return m
