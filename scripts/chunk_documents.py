import sys

from pathlib import Path
from collections import Counter
from statistics import mean, median


ROOT_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT_DIR))


from src.document_chunking import build_chunks


def main():

    try:

        chunks, manifest = build_chunks()

    except Exception as error:

        print(f"\n[ERROR] {error}")

        return 1

    chunk_lengths = [
        chunk["word_count"]
        for chunk in chunks
    ]

    document_distribution = Counter(
        chunk["document_id"]
        for chunk in chunks
    )

    version_distribution = Counter(
        chunk["python_version"]
        for chunk in chunks
    )

    source_words = manifest[
        "source_word_count"
    ]

    chunk_words = manifest[
        "chunk_word_count"
    ]

    redundancy = (
        (chunk_words / source_words - 1) * 100
        if source_words
        else 0
    )

    print("\n" + "=" * 65)

    print("DOCUMENT CHUNKING SUMMARY")

    print("=" * 65)

    print(
        f"Total documents: "
        f"{manifest['total_documents']}"
    )

    print(
        f"Total source blocks: "
        f"{manifest['total_source_blocks']:,}"
    )

    print(
        f"Total sections: "
        f"{manifest['total_sections']:,}"
    )

    print(
        f"Total chunks: "
        f"{len(chunks):,}"
    )

    print(
        f"Source word count: "
        f"{source_words:,}"
    )

    print(
        f"Chunk word count: "
        f"{chunk_words:,}"
    )

    print(
        f"Average chunk length: "
        f"{mean(chunk_lengths):.2f} words"
    )

    print(
        f"Median chunk length: "
        f"{median(chunk_lengths):.2f} words"
    )

    print(
        f"Minimum chunk length: "
        f"{min(chunk_lengths)} words"
    )

    print(
        f"Maximum chunk length: "
        f"{max(chunk_lengths)} words"
    )

    print(
        f"Overlap-induced redundancy: "
        f"{redundancy:.2f}%"
    )

    print(
        f"Source word coverage: "
        f"{manifest['source_word_coverage'] * 100:.2f}%"
    )

    print("\nCHUNKS PER PYTHON VERSION")

    for version, count in sorted(
        version_distribution.items()
    ):

        print(
            f"Python {version}: "
            f"{count:,} chunks"
        )

    print("\nCHUNKS PER DOCUMENT")

    for document_id, count in sorted(
        document_distribution.items()
    ):

        print(
            f"{document_id}: "
            f"{count:,}"
        )

    print("\nGENERATED FILES")

    print(
        "data/processed/document_chunks.jsonl"
    )

    print(
        "data/processed/chunk_manifest.json"
    )

    print("\n" + "=" * 65)

    print("DOCUMENT CHUNKING SUCCESSFUL")

    print("=" * 65)

    return 0


if __name__ == "__main__":

    sys.exit(main())