import hashlib
import json
import re

from pathlib import Path
from urllib.parse import quote

from bs4 import BeautifulSoup, Comment, NavigableString, Tag


ROOT_DIR = Path(__file__).resolve().parents[1]

RAW_DIR = ROOT_DIR / "data/raw"

PROCESSED_DIR = ROOT_DIR / "data/processed"

MANIFEST_PATH = RAW_DIR / "manifest.json"


UNWANTED_SELECTORS = """
script,
style,
noscript,
nav,
footer,
.headerlink,
.viewcode-link,
.linkcode-link,
.sphinxsidebar,
.related,
.copybtn,
button
"""


INLINE_TAGS = {
    "a",
    "span",
    "code",
    "em",
    "strong",
    "b",
    "i",
    "sup",
    "sub",
    "small",
    "tt",
    "abbr",
    "kbd",
    "samp",
    "var",
    "cite",
    "mark",
    "u",
    "s",
    "wbr",
    "img",
    "math"
}


HEADING_TAGS = {
    "h1", "h2", "h3",
    "h4", "h5", "h6"
}


NOTICE_CLASSES = {
    "admonition",
    "admonition-title",
    "versionadded",
    "versionchanged",
    "deprecated",
    "versionmodified",
    "warning",
    "note"
}


def normalize_text(text):
    """Normalize whitespace without altering technical text."""

    return re.sub(r"\s+", " ", text).strip()


def extract_main_content(html):
    """Extract the main documentation content."""

    soup = BeautifulSoup(html, "lxml")

    main_content = soup.select_one("div.body")

    if main_content is None:
        main_content = soup.select_one("main")

    if main_content is None:
        raise ValueError(
            "Main documentation content not found."
        )

    for element in main_content.select(
        UNWANTED_SELECTORS
    ):

        if element.parent is not None:
            element.decompose()

    for element in main_content.find_all("br"):
        element.replace_with("\n")

    return main_content


def get_plain_text(node):
    """Extract text while retaining inline technical syntax."""

    return normalize_text(
        node.get_text(separator="", strip=False)
    )


def find_source_anchor(node, main_content, fallback=None):
    """Find the nearest documentation section or API anchor."""

    current = node

    while isinstance(current, Tag):

        if current.get("id"):
            return current["id"]

        if current.name == "dd":

            signature = current.find_previous_sibling(
                "dt"
            )

            if signature and signature.get("id"):
                return signature["id"]

        if current is main_content:
            break

        current = current.parent

    return fallback


def find_api_definition(node, main_content):
    """Identify the API signature associated with a block."""

    current = node

    while isinstance(current, Tag):

        if current.name == "dt":
            return get_plain_text(current)

        if current.name == "dd":

            signature = current.find_previous_sibling(
                "dt"
            )

            if signature:
                return get_plain_text(signature)

        if current is main_content:
            break

        current = current.parent

    return None


def classify_paragraph(node):
    """Identify ordinary paragraphs, notices and list items."""

    for current in [node, *node.parents]:

        if not isinstance(current, Tag):
            continue

        classes = set(current.get("class", []))

        if classes.intersection(NOTICE_CLASSES):
            return "notice"

    if node.find_parent("li"):
        return "list_item"

    return "paragraph"


def extract_document_blocks(main_content, metadata):
    """Extract ordered content blocks with source metadata."""

    blocks = []

    heading_stack = []

    current_anchor = None

    document_id = metadata["document_id"]

    def emit_block(node, text, block_type):

        if block_type == "code":

            text = text.replace(
                "\r\n", "\n"
            ).strip("\r\n")

        else:
            text = normalize_text(text)

        if not text.strip():
            return

        block_number = len(blocks) + 1

        anchor = find_source_anchor(
            node,
            main_content,
            current_anchor
        )

        citation_url = metadata["source_url"]

        if anchor:

            citation_url += "#" + quote(
                anchor,
                safe="._-:"
            )

        heading_path = [
            heading
            for _, heading in heading_stack
        ]

        block = {
            "block_id": (
                f"{document_id}_b{block_number:05d}"
            ),
            "document_id": document_id,
            "module": metadata["module"],
            "python_version": metadata[
                "python_version"
            ],
            "block_order": block_number,
            "block_type": block_type,
            "heading_path": heading_path,
            "section_title": (
                heading_path[-1]
                if heading_path
                else metadata["title"]
            ),
            "api_definition": find_api_definition(
                node,
                main_content
            ),
            "source_anchor": anchor,
            "source_url": metadata["source_url"],
            "citation_url": citation_url,
            "text": text,
            "word_count": len(text.split()),
            "character_count": len(text)
        }

        blocks.append(block)

    def walk(node):

        nonlocal current_anchor

        if not isinstance(node, Tag):
            return

        name = node.name

        # Preserve the document heading hierarchy.

        if name in HEADING_TAGS:

            heading = get_plain_text(node)

            if not heading:
                return

            level = int(name[1])

            while (
                heading_stack
                and heading_stack[-1][0] >= level
            ):
                heading_stack.pop()

            heading_stack.append(
                (level, heading)
            )

            current_anchor = find_source_anchor(
                node,
                main_content
            )

            emit_block(
                node,
                heading,
                "heading"
            )

            return

        # Preserve code formatting and indentation.

        if name == "pre":

            emit_block(
                node,
                node.get_text(
                    separator="",
                    strip=False
                ),
                "code"
            )

            return

        # Preserve Python function and class signatures.

        if name == "dt":

            emit_block(
                node,
                get_plain_text(node),
                "signature"
            )

            return

        # Preserve paragraphs and version notices.

        if name == "p":

            emit_block(
                node,
                get_plain_text(node),
                classify_paragraph(node)
            )

            return

        # Convert tables into readable text rows.

        if name == "table":

            rows = []

            for row in node.find_all("tr"):

                if row.find_parent("table") is not node:
                    continue

                cells = row.find_all(
                    ["th", "td"],
                    recursive=False
                )

                values = [
                    get_plain_text(cell)
                    for cell in cells
                ]

                if any(values):

                    rows.append(
                        " | ".join(values)
                    )

            for row_text in rows:

                emit_block(
                    node,
                    row_text,
                    "table_row"
                )

            return

        # Recursively process nested content containers.
        # Group adjacent inline text to avoid fragmenting sentences.

        inline_buffer = []

        def flush_inline_buffer():

            if not inline_buffer:
                return

            text = "".join(inline_buffer)

            block_type = (
                "list_item"
                if name == "li"
                or node.find_parent("li")
                else "text"
            )

            emit_block(
                node,
                text,
                block_type
            )

            inline_buffer.clear()

        for child in node.children:

            if isinstance(child, Comment):
                continue

            if isinstance(child, NavigableString):

                inline_buffer.append(
                    str(child)
                )

            elif isinstance(child, Tag):

                if child.name in INLINE_TAGS:

                    inline_buffer.append(
                        child.get_text(
                            separator="",
                            strip=False
                        )
                    )

                else:

                    flush_inline_buffer()

                    walk(child)

        flush_inline_buffer()

    walk(main_content)

    return blocks


def process_document(metadata):
    """Clean one document and extract its metadata."""

    raw_path = ROOT_DIR / metadata["raw_path"]

    if not raw_path.exists():
        raise FileNotFoundError(raw_path)

    raw_content = raw_path.read_bytes()

    actual_hash = hashlib.sha256(
        raw_content
    ).hexdigest()

    if actual_hash != metadata["sha256"]:

        raise ValueError(
            "Raw document checksum mismatch: "
            f"{metadata['document_id']}"
        )

    main_content = extract_main_content(
        raw_content
    )

    blocks = extract_document_blocks(
        main_content,
        metadata
    )

    if not blocks:

        raise ValueError(
            "No content extracted from "
            f"{metadata['document_id']}"
        )

    heading_count = sum(
        block["block_type"] == "heading"
        for block in blocks
    )

    if heading_count == 0:

        raise ValueError(
            "No headings extracted from "
            f"{metadata['document_id']}"
        )

    cleaned_text = "\n\n".join(
        block["text"]
        for block in blocks
    )

    document = {
        "document_id": metadata["document_id"],
        "title": metadata["title"],
        "module": metadata["module"],
        "topic": metadata["topic"],
        "python_version": metadata[
            "python_version"
        ],
        "source_url": metadata["source_url"],
        "publisher": metadata["publisher"],
        "language": metadata["language"],
        "raw_path": metadata["raw_path"],
        "raw_sha256": actual_hash,
        "cleaned_sha256": hashlib.sha256(
            cleaned_text.encode("utf-8")
        ).hexdigest(),
        "raw_size_bytes": len(raw_content),
        "cleaned_size_bytes": len(
            cleaned_text.encode("utf-8")
        ),
        "character_count": len(cleaned_text),
        "word_count": len(cleaned_text.split()),
        "block_count": len(blocks),
        "heading_count": heading_count,
        "code_block_count": sum(
            block["block_type"] == "code"
            for block in blocks
        ),
        "signature_count": sum(
            block["block_type"] == "signature"
            for block in blocks
        ),
        "notice_count": sum(
            block["block_type"] == "notice"
            for block in blocks
        ),
        "text": cleaned_text
    }

    return document, blocks


def write_jsonl(records, output_path):
    """Save records using JSON Lines format."""

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        output_path,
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


def validate_processed_collection(
    documents,
    blocks,
    expected_count
):
    """Validate the complete processed collection."""

    if len(documents) != expected_count:
        raise ValueError(
            "Incorrect processed document count."
        )

    document_ids = [
        document["document_id"]
        for document in documents
    ]

    block_ids = [
        block["block_id"]
        for block in blocks
    ]

    if len(set(document_ids)) != len(document_ids):
        raise ValueError(
            "Duplicate document IDs detected."
        )

    if len(set(block_ids)) != len(block_ids):
        raise ValueError(
            "Duplicate block IDs detected."
        )

    document_id_set = set(document_ids)

    for block in blocks:

        if block["document_id"] not in document_id_set:
            raise ValueError(
                "Orphan content block detected."
            )

        if not block["text"].strip():
            raise ValueError(
                "Empty content block detected."
            )

    for document in documents:

        document_blocks = [
            block
            for block in blocks
            if block["document_id"]
            == document["document_id"]
        ]

        if len(document_blocks) != document["block_count"]:
            raise ValueError(
                "Document block count mismatch."
            )

        reconstructed_text = "\n\n".join(
            block["text"]
            for block in document_blocks
        )

        if reconstructed_text != document["text"]:
            raise ValueError(
                "Document reconstruction failed."
            )

        for block in document_blocks:

            if (
                block["python_version"]
                != document["python_version"]
                or block["source_url"]
                != document["source_url"]
            ):

                raise ValueError(
                    "Block metadata mismatch."
                )


def clean_documents():
    """Execute the complete document cleaning pipeline."""

    with open(
        MANIFEST_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        manifest = json.load(file)

    source_documents = manifest["documents"]

    processed_documents = []

    all_blocks = []

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    print("=" * 65)
    print("DOCUMENT CLEANING AND METADATA EXTRACTION")
    print("=" * 65)

    print(
        f"\nDocuments to process: "
        f"{len(source_documents)}\n"
    )

    for index, metadata in enumerate(
        source_documents,
        start=1
    ):

        document, blocks = process_document(
            metadata
        )

        processed_documents.append(
            document
        )

        all_blocks.extend(blocks)

        print(
            f"[{index}/{len(source_documents)}] "
            f"{document['document_id']}"
        )

        print(
            f"  Words: {document['word_count']:,} | "
            f"Blocks: {document['block_count']:,} | "
            f"Code blocks: {document['code_block_count']:,}"
        )

    validate_processed_collection(
        processed_documents,
        all_blocks,
        manifest["total_documents"]
    )

    write_jsonl(
        processed_documents,
        PROCESSED_DIR / "cleaned_documents.jsonl"
    )

    write_jsonl(
        all_blocks,
        PROCESSED_DIR / "document_blocks.jsonl"
    )

    return processed_documents, all_blocks