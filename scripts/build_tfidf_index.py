"""Build the TF-IDF baseline index using corpus data only."""
import sys
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import sklearn
from src.retrieval.tfidf_retriever import TfidfRetriever, read_jsonl, sha256


def main():
    source = ROOT / 'data/processed/document_chunks.jsonl'
    manifest = json.loads((source.parent / 'chunk_manifest.json').read_text(encoding='utf-8'))
    source_hash = sha256(source)
    if source_hash != manifest['chunks_sha256']:
        raise ValueError('Chunk checksum differs from Step 4 manifest.')
    chunks = read_jsonl(source)
    if len(chunks) != manifest['total_chunks']:
        raise ValueError('Chunk count mismatch.')
    retriever = TfidfRetriever(chunks)
    path = ROOT / 'artifacts/indexes/tfidf_index.joblib'
    retriever.save(path, source_hash)
    loaded = TfidfRetriever.load(path, source_hash)
    query = 'Python multiprocessing start method'
    assert loaded.search(query) == retriever.search(query), 'Index round-trip failed.'
    info = {
        'method': 'tfidf_cosine', 'source_sha256': source_hash,
        'index_sha256': sha256(path), 'sklearn_version': sklearn.__version__,
        'total_chunks': len(chunks), 'total_documents': len({c['document_id'] for c in chunks}),
        'vocabulary_size': len(retriever.vectorizer.vocabulary_),
        'matrix_shape': list(retriever.matrix.shape), 'nonzero_entries': int(retriever.matrix.nnz),
        'matrix_density': float(retriever.matrix.nnz / (retriever.matrix.shape[0]*retriever.matrix.shape[1])),
        'index_size_bytes': path.stat().st_size,
        'parameters': {'ngram_range': [1,2], 'min_df': 1, 'lowercase': True, 'sublinear_tf': True, 'norm': 'l2', 'token_pattern': retriever.vectorizer.token_pattern},
        'zero_score_policy': 'exclude', 'tie_break': 'corpus_order',
        'roundtrip_verified': True,
    }
    (path.parent / 'tfidf_index_manifest.json').write_text(json.dumps(info, indent=2), encoding='utf-8')
    print('TF-IDF BASELINE INDEX SUCCESSFUL')
    print(f"Documents: {info['total_documents']} | Chunks: {info['total_chunks']}")
    print(f"Vocabulary size: {info['vocabulary_size']:,}")
    print(f"Sparse matrix shape: {tuple(info['matrix_shape'])}")
    print(f"Index size: {info['index_size_bytes']/1024:.2f} KB")
    print('Index reload verified: True')
    print('Final test questions were not loaded.')


if __name__ == '__main__':
    main()
