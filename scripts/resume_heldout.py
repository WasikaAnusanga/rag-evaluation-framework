"""Resume an existing held-out experiment without changing frozen source files.

The original CLI makes --live and --resume mutually exclusive. This wrapper
calls its existing checkpoint-validated recovery path, never starts a new run,
and never repeats recorded questions (including failures).
"""
from __future__ import annotations
import argparse
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import evaluate_heldout as heldout
from src.generation.rag_pipeline import RAGPipeline


def resume(root: Path, category: str, *, pipeline_factory=RAGPipeline.load) -> int:
    root = Path(root)
    if category not in heldout.CATEGORIES:
        raise ValueError('Unknown category.')
    directory = root / 'outputs/rag_runs' / heldout.RUN_IDS[category]
    if not directory.is_dir() or not (root / heldout.FREEZE).is_file():
        raise ValueError('Existing checkpoint and frozen protocol required; start a new run with evaluate_heldout.py --live.')
    frozen = heldout.protocol(root)
    questions = heldout.load_category(root, category, frozen)
    base = heldout.base_manifest(root, category, frozen)
    records, manifest = heldout.checkpoint_records(directory, base, questions)
    if manifest['completed']:
        print(f'{category}: {len(records)}/{len(questions)} already recorded; no requests made.')
        return 0
    pipeline = pipeline_factory(root, live=True)
    try:
        return 0 if heldout.run_category(root, category, pipeline, questions, base, resume=True) else 1
    finally:
        pipeline.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--category', required=True, choices=heldout.CATEGORIES)
    args = parser.parse_args()
    return resume(ROOT, args.category)


if __name__ == '__main__':
    sys.exit(main())
