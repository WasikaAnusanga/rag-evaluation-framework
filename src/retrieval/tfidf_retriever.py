"""Deterministic lexical retrieval over the Step 4 chunk collection."""
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_jsonl(path):
    with Path(path).open(encoding='utf-8') as f:
        return [json.loads(line) for line in f if line.strip()]


class TfidfRetriever:
    """Rank chunks by cosine similarity (L2-normalized TF-IDF vectors)."""

    def __init__(self, chunks):
        self.chunks = list(chunks)
        if not self.chunks:
            raise ValueError('Chunk collection is empty.')
        ids = [c['chunk_id'] for c in self.chunks]
        if len(ids) != len(set(ids)):
            raise ValueError('Duplicate chunk IDs.')
        if any(not c['retrieval_text'].strip() for c in self.chunks):
            raise ValueError('Empty retrieval text.')
        self.vectorizer = TfidfVectorizer(
            lowercase=True,
            token_pattern=r'(?u)\b(?:\d+(?:\.\d+)+|\w+)\b',
            ngram_range=(1, 2),
            min_df=1,
            sublinear_tf=True,
            norm='l2',
            dtype=np.float32,
        )
        self.matrix = self.vectorizer.fit_transform(
            [c['retrieval_text'] for c in self.chunks]
        ).tocsr()

    def search(self, query, top_k=5):
        if not isinstance(query, str) or not query.strip():
            raise ValueError('Query must be non-empty text.')
        if type(top_k) is not int or top_k < 1:
            raise ValueError('top_k must be a positive integer.')
        vector = self.vectorizer.transform([query])
        scores = (self.matrix @ vector.T).toarray().ravel()
        # No artificial matches for all-zero or out-of-vocabulary queries.
        candidates = np.flatnonzero(scores > 0)
        # Sort descending by score, then ascending by corpus row for ties.
        ranked = candidates[np.lexsort((candidates, -scores[candidates]))][:top_k]
        return [dict(self.chunks[int(i)], rank=rank, score=float(np.clip(scores[i], 0, 1)))
                for rank, i in enumerate(ranked, 1)]

    def save(self, path, source_hash):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        # Save plain components, not the class itself, for portable imports.
        joblib.dump({'format_version': 1, 'sklearn_version': sklearn.__version__,
                     'source_sha256': source_hash, 'chunks': self.chunks,
                     'vectorizer': self.vectorizer, 'matrix': self.matrix}, path, compress=3)

    @classmethod
    def load(cls, path, expected_source_hash):
        # Only load joblib files generated locally by this project.
        payload = joblib.load(path)
        if payload['format_version'] != 1:
            raise ValueError('Unsupported index format; rebuild index.')
        if payload['sklearn_version'] != sklearn.__version__:
            raise ValueError('Scikit-learn version changed; rebuild index.')
        if payload['source_sha256'] != expected_source_hash:
            raise ValueError('Chunk collection changed; rebuild index.')
        obj = cls.__new__(cls)
        obj.chunks = payload['chunks']
        obj.vectorizer = payload['vectorizer']
        obj.matrix = payload['matrix']
        if obj.matrix.shape != (len(obj.chunks), len(obj.vectorizer.vocabulary_)):
            raise ValueError('Index dimensions are inconsistent.')
        return obj
