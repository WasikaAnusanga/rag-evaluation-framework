import hashlib
import json
import re

from collections import defaultdict
from itertools import groupby
from pathlib import Path

import yaml


ROOT_DIR = Path(__file__).resolve().parents[1]

PROCESSED_DIR = ROOT_DIR / "data/processed"

CONFIG_PATH = ROOT_DIR / "config/settings.yaml"

BLOCKS_PATH = PROCESSED_DIR / "document_blocks.jsonl"

DOCUMENTS_PATH = PROCESSED_DIR / "cleaned_documents.jsonl"

CHUNKS_PATH = PROCESSED_DIR / "document_chunks.jsonl"

MANIFEST_PATH = PROCESSED_DIR / "chunk_manifest.json"


def read_jsonl(file_path):
    """Load a JSON Lines dataset."""

    with open(
        file_path,
        "r",
        encoding="utf-8"
    ) as file:

        return [
            json.loads(line)
            for line in file
            if line.strip()
        ]


def write_jsonl(records, file_path):
    """Save records in JSON Lines format."""

    file_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        file_path,
        "w",
        encoding="utf-8"
    ) as file:

        for record in records:

            file.write(
                json.dumps(
                    record,
                    ensure_ascii=False
                ) + "\n"
            )


def file_sha256(file_path):
    """Calculate a file integrity checksum."""

    return hashlib.sha256(
        file_path.read_bytes()
    ).hexdigest()


def validate_parameters(chunk_size, chunk_overlap):
    """Validate chunking configuration."""

    if type(chunk_size) is not int:
        raise ValueError(
            "Chunk size must be an integer."
        )

    if type(chunk_overlap) is not int:
        raise ValueError(
            "Chunk overlap must be an integer."
        )

    if chunk_size <= 0:
        raise ValueError(
            "Chunk size must be positive."
        )

    if not 0 <= chunk_overlap < chunk_size:
        raise ValueError(
            "Chunk overlap must be non-negative "
            "and smaller than chunk size."
        )


def load_chunking_config():
    """Load chunking settings."""

    with open(
        CONFIG_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        config = yaml.safe_load(file)

    chunk_config = config["chunking"]

    if chunk_config["unit"] != "words":
        raise ValueError(
            "Only word-based chunking is supported."
        )

    chunk_size = chunk_config["chunk_size"]

    chunk_overlap = chunk_config["chunk_overlap"]

    validate_parameters(
        chunk_size,
        chunk_overlap
    )

    return chunk_config


def create_section_chunks(
    section_blocks,
    section_id,
    chunk_size,
    chunk_overlap
):
    """Create overlapping chunks within one section."""

    if not section_blocks:
        return []

    validate_parameters(
        chunk_size,
        chunk_overlap
    )

    first_block = section_blocks[0]

    document_id = first_block["document_id"]

    python_version = first_block["python_version"]

    module = first_block["module"]

    heading_path = first_block["heading_path"]

    section_title = first_block["section_title"]

    # Validate section boundaries.

    for block in section_blocks:

        if (
            block["document_id"] != document_id
            or block["python_version"] != python_version
            or block["heading_path"] != heading_path
        ):

            raise ValueError(
                "Inconsistent section metadata."
            )

    # Record the word boundaries of every source block.

    block_ranges = []

    current_word = 0

    for block in section_blocks:

        word_count = len(
            block["text"].split()
        )

        block_ranges.append({

            "block": block,

            "start": current_word,

            "end": current_word + word_count

        })

        current_word += word_count

    # Preserve the original paragraph and code formatting.

    section_text = "\n\n".join(
        block["text"]
        for block in section_blocks
    )

    word_matches = list(
        re.finditer(r"\S+", section_text)
    )

    total_words = len(word_matches)

    if total_words == 0:
        return []

    if total_words != current_word:
        raise ValueError(
            "Section word count mismatch."
        )

    stride = chunk_size - chunk_overlap

    chunks = []

    start = 0

    previous_end = 0

    while start < total_words:

        end = min(
            start + chunk_size,
            total_words
        )

        # Slice the original text instead of joining
        # words, which would destroy code indentation.

        if start == 0:

            char_start = 0

        else:

            char_start = word_matches[
                start - 1
            ].end()

        if end == total_words:

            char_end = len(section_text)

        else:

            char_end = word_matches[
                end - 1
            ].end()

        chunk_text = section_text[
            char_start:char_end
        ]

        block_spans = []

        contributing_blocks = []

        for block_range in block_ranges:

            intersection_start = max(
                start,
                block_range["start"]
            )

            intersection_end = min(
                end,
                block_range["end"]
            )

            if intersection_start >= intersection_end:
                continue

            block = block_range["block"]

            contributing_blocks.append(block)

            block_spans.append({

                "block_id": block["block_id"],

                "word_start": (
                    intersection_start
                    - block_range["start"]
                ),

                "word_end": (
                    intersection_end
                    - block_range["start"]
                )

            })

        block_ids = [
            block["block_id"]
            for block in contributing_blocks
        ]

        citation_urls = list(dict.fromkeys(
            block["citation_url"]
            for block in contributing_blocks
        ))

        api_definitions = list(dict.fromkeys(
            block["api_definition"]
            for block in contributing_blocks
            if block.get("api_definition")
        ))

        block_types = list(dict.fromkeys(
            block["block_type"]
            for block in contributing_blocks
        ))

        heading_text = " > ".join(
            heading_path
        )

        retrieval_text = (
            f"Python {python_version}\n"
            f"Module: {module}\n"
            f"Section: {heading_text}\n\n"
            f"{chunk_text}"
        )

        chunk = {

            "document_id": document_id,

            "section_id": section_id,

            "module": module,

            "python_version": python_version,

            "heading_path": heading_path,

            "section_title": section_title,

            "source_url": first_block["source_url"],

            "citation_urls": citation_urls,

            "api_definitions": api_definitions,

            "block_ids": block_ids,

            "block_spans": block_spans,

            "block_types": block_types,

            "section_word_start": start,

            "section_word_end": end,

            "overlap_with_previous": (
                max(0, previous_end - start)
            ),

            "word_count": end - start,

            "character_count": len(chunk_text),

            "retrieval_word_count": len(
                retrieval_text.split()
            ),

            "contains_code": (
                "code" in block_types
            ),

            "contains_notice": (
                "notice" in block_types
            ),

            "contains_signature": (
                "signature" in block_types
            ),

            "text": chunk_text,

            "retrieval_text": retrieval_text

        }

        chunks.append(chunk)

        previous_end = end

        if end == total_words:
            break

        start += stride

    return chunks


def chunk_document(
    document_blocks,
    chunk_size,
    chunk_overlap
):
    """Split one document into section-aware chunks."""

    if not document_blocks:
        return []

    validate_parameters(
        chunk_size,
        chunk_overlap
    )

    document_blocks = sorted(
        document_blocks,
        key=lambda block: block["block_order"]
    )

    document_id = document_blocks[0][
        "document_id"
    ]

    if any(
        block["document_id"] != document_id
        for block in document_blocks
    ):

        raise ValueError(
            "Multiple documents supplied."
        )

    section_groups = groupby(

        document_blocks,

        key=lambda block: tuple(
            block["heading_path"]
        )

    )

    document_chunks = []

    for section_number, (_, group) in enumerate(
        section_groups,
        start=1
    ):

        section_blocks = list(group)

        section_id = (
            f"{document_id}_s{section_number:04d}"
        )

        section_chunks = create_section_chunks(

            section_blocks,

            section_id,

            chunk_size,

            chunk_overlap

        )

        for chunk in section_chunks:

            chunk_number = (
                len(document_chunks) + 1
            )

            chunk["chunk_id"] = (
                f"{document_id}_c{chunk_number:05d}"
            )

            chunk["chunk_order"] = chunk_number

            document_chunks.append(chunk)

    return document_chunks


def validate_chunks(
    chunks,
    blocks,
    chunk_size,
    chunk_overlap
):
    """Validate chunk quality and source evidence coverage."""

    validate_parameters(
        chunk_size,
        chunk_overlap
    )

    if not chunks or not blocks:
        raise ValueError(
            "Empty chunk or block collection."
        )

    chunk_ids = [
        chunk["chunk_id"]
        for chunk in chunks
    ]

    if len(set(chunk_ids)) != len(chunk_ids):
        raise ValueError(
            "Duplicate chunk IDs detected."
        )

    blocks_by_id = {
        block["block_id"]: block
        for block in blocks
    }

    if len(blocks_by_id) != len(blocks):
        raise ValueError(
            "Duplicate source block IDs detected."
        )

    source_words = {
        block_id: block["text"].split()
        for block_id, block in blocks_by_id.items()
    }

    covered_words = defaultdict(set)

    previous_by_section = {}

    for chunk in chunks:

        words = chunk["text"].split()

        if not words:
            raise ValueError(
                "Empty chunk detected."
            )

        if len(words) != chunk["word_count"]:
            raise ValueError(
                "Incorrect chunk word count."
            )

        if len(words) > chunk_size:
            raise ValueError(
                "Chunk size limit exceeded."
            )

        if (
            chunk["section_word_end"]
            - chunk["section_word_start"]
            != len(words)
        ):

            raise ValueError(
                "Invalid section word boundaries."
            )

        expected_words = []

        expected_block_ids = []

        for span in chunk["block_spans"]:

            block_id = span["block_id"]

            if block_id not in blocks_by_id:
                raise ValueError(
                    "Unknown source block ID."
                )

            source_block = blocks_by_id[
                block_id
            ]

            if (
                source_block["document_id"]
                != chunk["document_id"]

                or source_block["python_version"]
                != chunk["python_version"]

                or source_block["heading_path"]
                != chunk["heading_path"]

                or source_block["source_url"]
                != chunk["source_url"]
            ):

                raise ValueError(
                    "Chunk source metadata mismatch."
                )

            start = span["word_start"]

            end = span["word_end"]

            original_words = source_words[
                block_id
            ]

            if not 0 <= start < end <= len(
                original_words
            ):

                raise ValueError(
                    "Invalid source block word range."
                )

            expected_words.extend(
                original_words[start:end]
            )

            expected_block_ids.append(
                block_id
            )

            covered_words[block_id].update(
                range(start, end)
            )

        if expected_words != words:
            raise ValueError(
                "Chunk evidence reconstruction failed."
            )

        if expected_block_ids != chunk["block_ids"]:
            raise ValueError(
                "Chunk block ID mismatch."
            )

        section_id = chunk["section_id"]

        previous = previous_by_section.get(
            section_id
        )

        if previous is None:

            if (
                chunk["section_word_start"] != 0
                or chunk["overlap_with_previous"] != 0
            ):

                raise ValueError(
                    "Invalid first chunk in section."
                )

        else:

            actual_overlap = (
                previous["section_word_end"]
                - chunk["section_word_start"]
            )

            if (
                actual_overlap != chunk_overlap
                or chunk["overlap_with_previous"]
                != chunk_overlap
            ):

                raise ValueError(
                    "Incorrect chunk overlap."
                )

            if (
                chunk["section_word_end"]
                <= previous["section_word_end"]
            ):

                raise ValueError(
                    "Chunk does not advance."
                )

        previous_by_section[
            section_id
        ] = chunk

    # Confirm every word of every source block is covered.

    for block_id, words in source_words.items():

        if covered_words[block_id] != set(
            range(len(words))
        ):

            raise ValueError(
                f"Incomplete evidence coverage: "
                f"{block_id}"
            )


def build_chunks():
    """Execute the complete document chunking pipeline."""

    config = load_chunking_config()

    chunk_size = config["chunk_size"]

    chunk_overlap = config["chunk_overlap"]

    documents = read_jsonl(DOCUMENTS_PATH)

    blocks = read_jsonl(BLOCKS_PATH)

    blocks_by_document = defaultdict(list)

    for block in blocks:

        blocks_by_document[
            block["document_id"]
        ].append(block)

    document_ids = [
        document["document_id"]
        for document in documents
    ]

    if len(set(document_ids)) != len(document_ids):
        raise ValueError(
            "Duplicate document IDs."
        )

    if set(document_ids) != set(blocks_by_document):
        raise ValueError(
            "Document and block collections do not match."
        )

    all_chunks = []

    print("=" * 65)

    print("DOCUMENT CHUNKING PIPELINE")

    print("=" * 65)

    print(f"\nChunk size: {chunk_size} words")

    print(f"Chunk overlap: {chunk_overlap} words")

    print(
        f"Stride: "
        f"{chunk_size - chunk_overlap} words"
    )

    print(
        f"Source documents: "
        f"{len(documents)}"
    )

    print(
        f"Source blocks: "
        f"{len(blocks):,}\n"
    )

    for index, document in enumerate(
        documents,
        start=1
    ):

        document_id = document["document_id"]

        document_blocks = blocks_by_document[
            document_id
        ]

        document_chunks = chunk_document(

            document_blocks,

            chunk_size,

            chunk_overlap

        )

        all_chunks.extend(document_chunks)

        print(
            f"[{index}/{len(documents)}] "
            f"{document_id}: "
            f"{len(document_chunks):,} chunks"
        )

    validate_chunks(

        all_chunks,

        blocks,

        chunk_size,

        chunk_overlap

    )

    write_jsonl(
        all_chunks,
        CHUNKS_PATH
    )

    manifest = {

        "chunking_strategy": (
            "section_aware_sliding_window"
        ),

        "chunk_size": chunk_size,

        "chunk_overlap": chunk_overlap,

        "stride": (
            chunk_size - chunk_overlap
        ),

        "unit": "words",

        "total_documents": len(documents),

        "total_source_blocks": len(blocks),

        "total_chunks": len(all_chunks),

        "total_sections": len({

            chunk["section_id"]

            for chunk in all_chunks

        }),

        "source_word_count": sum(

            len(block["text"].split())

            for block in blocks

        ),

        "chunk_word_count": sum(

            chunk["word_count"]

            for chunk in all_chunks

        ),

        "source_word_coverage": 1.0,

        "source_blocks_sha256": file_sha256(
            BLOCKS_PATH
        ),

        "source_documents_sha256": file_sha256(
            DOCUMENTS_PATH
        ),

        "chunks_sha256": file_sha256(
            CHUNKS_PATH
        )

    }

    with open(
        MANIFEST_PATH,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(

            manifest,

            file,

            indent=4,

            ensure_ascii=False

        )

    return all_chunks, manifest