"""Generate corpus-only MiniLM embeddings, pinned to the Step 5 model snapshot."""
import argparse
import importlib.metadata
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import numpy as np
import yaml
from src.retrieval.semantic_embedder import (MODEL_ID, SemanticEmbedder, read_jsonl, sha256, load_embedding_artifacts)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--batch-size',type=int,default=32)
    parser.add_argument('--device',default='cpu',choices=['cpu','cuda'])
    args=parser.parse_args()
    if args.batch_size < 1:
        parser.error('--batch-size must be positive')
    source=ROOT/'data/processed/document_chunks.jsonl'
    chunk_manifest=json.loads((source.parent/'chunk_manifest.json').read_text(encoding='utf-8'))
    source_hash=sha256(source)
    chunks=read_jsonl(source)
    if source_hash != chunk_manifest['chunks_sha256'] or len(chunks)!=chunk_manifest['total_chunks'] or len({c['chunk_id'] for c in chunks})!=len(chunks):
        raise ValueError('Chunk integrity check failed.')
    settings=yaml.safe_load((ROOT/'config/settings.yaml').read_text(encoding='utf-8'))
    model_id=settings['retrieval']['embedding_model']
    if model_id!=MODEL_ID:
        raise ValueError('Unexpected embedding model in settings.yaml.')
    eda=json.loads((ROOT/'outputs/metrics/eda_summary.json').read_text(encoding='utf-8'))
    if eda['source_chunks_sha256']!=source_hash or eda['embedding_model']!=model_id:
        raise ValueError('Step 5 token audit does not match current corpus/model.')
    revision=eda.get('tokenizer_revision')
    if not isinstance(revision,str) or not re.fullmatch(r'[0-9a-f]{40}',revision):
        from huggingface_hub import hf_hub_download
        config_path=Path(hf_hub_download(repo_id=model_id,filename='sentence_bert_config.json'))
        revision=config_path.parent.name
        if not re.fullmatch(r'[0-9a-f]{40}',revision):
            raise ValueError('Could not resolve an immutable model snapshot.')
    print(f'Model: {model_id}\nRevision: {revision}\nDevice: {args.device}')
    embedder=SemanticEmbedder(model_id,revision,device=args.device)
    if embedder.dimension!=384 or embedder.max_seq_length!=int(eda['embedding_token_limit']):
        raise ValueError('Model dimension or token limit differs from Step 5.')
    # Compare the custom token path with the model's own public encode method
    # on short text to detect unexpected API/model changes before full inference.
    probe=['Python queue shutdown','multiprocessing start methods']
    actual,_=embedder.embed_texts(probe,batch_size=2)
    native=embedder.model.encode(probe,normalize_embeddings=True,convert_to_numpy=True,show_progress_bar=False)
    if not np.allclose(actual,native,atol=2e-4,rtol=2e-4):
        raise ValueError('Native model equivalence check failed. Do not build the index.')
    print('Native short-text embedding check: PASS')
    start=time.perf_counter()
    vectors,audit=embedder.embed_texts([c['retrieval_text'] for c in chunks],args.batch_size,progress=True)
    elapsed=time.perf_counter()-start
    if sha256(source)!=source_hash:
        raise ValueError('Corpus changed during embedding generation.')
    rows=[dict(a,row_index=i,chunk_id=c['chunk_id'],document_id=c['document_id'],module=c['module'],python_version=c['python_version']) for i,(c,a) in enumerate(zip(chunks,audit))]
    if len(rows)!=len(chunks):
        raise ValueError('Incomplete embedding audit.')
    out=ROOT/'artifacts/embeddings';out.mkdir(parents=True,exist_ok=True)
    np.save(out/'document_embeddings.npy',vectors,allow_pickle=False)
    with (out/'embedding_rows.jsonl').open('w',encoding='utf-8') as f:
        for row in rows:
            f.write(json.dumps(row,ensure_ascii=False)+'\n')
    manifest={'format_version':1,'model_name':model_id,'model_revision':revision,'device':args.device,
        'embedding_dimension':embedder.dimension,'max_seq_length':embedder.max_seq_length,'special_tokens':embedder.special_tokens,
        'content_token_capacity':embedder.capacity,'window_overlap_tokens':embedder.overlap,
        'aggregation':'new-token-weighted mean of normalized window embeddings, L2-normalized',
        'dtype':'float32','normalized':True,'total_chunks':len(chunks),'total_documents':len({c['document_id'] for c in chunks}),
        'total_windows':sum(a['window_count'] for a in audit),'multi_window_chunks':sum(a['would_truncate'] for a in audit),
        'all_tokens_covered':True,'native_short_text_check':True,'elapsed_seconds':elapsed,'batch_size':args.batch_size,
        'source_chunks_sha256':source_hash,'embeddings_sha256':sha256(out/'document_embeddings.npy'),'rows_sha256':sha256(out/'embedding_rows.jsonl'),
        'package_versions':{p:importlib.metadata.version(p) for p in ['sentence-transformers','transformers','torch','numpy']}}
    (out/'embedding_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    load_embedding_artifacts(ROOT)
    print('\nSEMANTIC EMBEDDING GENERATION SUCCESSFUL')
    print(f'Embedding matrix: {vectors.shape} | dtype: {vectors.dtype}')
    print(f'Total windows: {manifest["total_windows"]} | Multi-window chunks: {manifest["multi_window_chunks"]}')
    print('Content token coverage: 100% | Artifact validation: PASS')
    print(f'Embedding time: {elapsed:.2f} seconds')
    print('No development or final test questions loaded.')

if __name__=='__main__':
    main()
