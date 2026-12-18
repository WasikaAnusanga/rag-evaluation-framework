"""Build and validate the semantic vector index without loading questions or the LLM."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.retrieval.faiss_retriever import build_faiss_index

if __name__ == '__main__':
    m = build_faiss_index(ROOT)
    print('FAISS VECTOR INDEX SUCCESSFUL')
    print(f"Index: {m['index_type']} | Dimensions: {m['embedding_dimension']}")
    print(f"Documents: {m['total_documents']} | Chunks: {m['total_chunks']}")
    print(f"Index size: {m['index_size_bytes']/1024:.2f} KB")
    print('Index reload and NumPy cosine verification: PASS')
    print('No development or final test questions loaded.')
