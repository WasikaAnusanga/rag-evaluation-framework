import sys

from pathlib import Path
from collections import Counter


ROOT_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT_DIR))


from src.document_cleaning import clean_documents


def main():

    try:

        documents, blocks = clean_documents()

    except Exception as error:

        print(f"\n[ERROR] {error}")

        return 1

    total_words = sum(
        document["word_count"]
        for document in documents
    )

    raw_size = sum(
        document["raw_size_bytes"]
        for document in documents
    )

    cleaned_size = sum(
        document["cleaned_size_bytes"]
        for document in documents
    )

    size_reduction = (
        (1 - cleaned_size / raw_size) * 100
        if raw_size
        else 0
    )

    block_distribution = Counter(
        block["block_type"]
        for block in blocks
    )

    print("\n" + "=" * 65)
    print("DOCUMENT CLEANING SUMMARY")
    print("=" * 65)

    print(f"Processed documents: {len(documents)}")

    print(f"Total content blocks: {len(blocks):,}")

    print(f"Total words: {total_words:,}")

    print(
        f"Raw HTML size: "
        f"{raw_size / 1024:.2f} KB"
    )

    print(
        f"Cleaned text size: "
        f"{cleaned_size / 1024:.2f} KB"
    )

    print(
        f"Text size reduction: "
        f"{size_reduction:.2f}%"
    )

    print("\nCONTENT BLOCK DISTRIBUTION")

    for block_type, count in sorted(
        block_distribution.items()
    ):

        print(f"{block_type}: {count:,}")

    print("\nGENERATED FILES")

    print("data/processed/cleaned_documents.jsonl")

    print("data/processed/document_blocks.jsonl")

    print("\n" + "=" * 65)
    print("DOCUMENT CLEANING SUCCESSFUL")
    print("=" * 65)

    return 0


if __name__ == "__main__":
    sys.exit(main())