import pytest


from src.document_chunking import (

    validate_parameters,

    chunk_document,

    validate_chunks

)


def make_block(

    block_number,

    text,

    heading="Main Section",

    block_type="paragraph",

    version="3.14"

):

    return {

        "block_id": (
            f"test_document_b{block_number:05d}"
        ),

        "document_id": "test_document",

        "module": "test_module",

        "python_version": version,

        "block_order": block_number,

        "block_type": block_type,

        "heading_path": [heading],

        "section_title": heading,

        "api_definition": None,

        "source_url": (
            "https://example.com/test.html"
        ),

        "citation_url": (
            "https://example.com/test.html#section"
        ),

        "text": text,

        "word_count": len(text.split())

    }


def test_chunk_size_and_overlap():

    text = " ".join(

        f"word{i}"

        for i in range(25)

    )

    blocks = [
        make_block(1, text)
    ]

    chunks = chunk_document(

        blocks,

        chunk_size=10,

        chunk_overlap=2

    )

    assert len(chunks) == 3

    assert chunks[0]["word_count"] == 10

    assert chunks[1]["word_count"] == 10

    assert chunks[2]["word_count"] == 9

    assert [

        chunk["section_word_start"]

        for chunk in chunks

    ] == [0, 8, 16]

    assert (

        chunks[0]["text"].split()[-2:]

        == chunks[1]["text"].split()[:2]

    )

    assert (

        chunks[1]["text"].split()[-2:]

        == chunks[2]["text"].split()[:2]

    )


def test_short_section():

    blocks = [

        make_block(

            1,

            "Python supports concurrent programming."

        )

    ]

    chunks = chunk_document(

        blocks,

        chunk_size=200,

        chunk_overlap=40

    )

    assert len(chunks) == 1

    assert chunks[0]["word_count"] == 4

    assert chunks[0]["overlap_with_previous"] == 0


def test_section_boundary_preservation():

    blocks = [

        make_block(

            1,

            "First section content.",

            heading="Section A"

        ),

        make_block(

            2,

            "Second section content.",

            heading="Section B"

        )

    ]

    chunks = chunk_document(

        blocks,

        chunk_size=200,

        chunk_overlap=40

    )

    assert len(chunks) == 2

    assert (

        chunks[0]["section_id"]

        != chunks[1]["section_id"]

    )

    assert chunks[0]["heading_path"] == [

        "Section A"

    ]

    assert chunks[1]["heading_path"] == [

        "Section B"

    ]

    assert (

        "Second section"

        not in chunks[0]["text"]

    )


def test_code_format_preservation():

    code = (

        "def calculate():\n"

        "    value = 42\n"

        "    return value"

    )

    blocks = [

        make_block(

            1,

            code,

            block_type="code"

        )

    ]

    chunks = chunk_document(

        blocks,

        chunk_size=200,

        chunk_overlap=40

    )

    assert chunks[0]["text"] == code

    assert chunks[0]["contains_code"]


def test_block_span_reconstruction():

    blocks = [

        make_block(

            1,

            "one two three"

        ),

        make_block(

            2,

            "four five six"

        )

    ]

    chunks = chunk_document(

        blocks,

        chunk_size=4,

        chunk_overlap=1

    )

    assert len(chunks) == 2

    assert chunks[0]["block_spans"] == [

        {

            "block_id": "test_document_b00001",

            "word_start": 0,

            "word_end": 3

        },

        {

            "block_id": "test_document_b00002",

            "word_start": 0,

            "word_end": 1

        }

    ]

    validate_chunks(

        chunks,

        blocks,

        chunk_size=4,

        chunk_overlap=1

    )


def test_incomplete_evidence_detection():

    blocks = [

        make_block(

            1,

            " ".join(

                f"word{i}"

                for i in range(25)

            )

        )

    ]

    chunks = chunk_document(

        blocks,

        chunk_size=10,

        chunk_overlap=2

    )

    incomplete_chunks = chunks[:-1]

    with pytest.raises(

        ValueError,

        match="Incomplete evidence coverage"

    ):

        validate_chunks(

            incomplete_chunks,

            blocks,

            chunk_size=10,

            chunk_overlap=2

        )


def test_invalid_chunk_parameters():

    invalid_parameters = [

        (0, 0),

        (100, 100),

        (100, 120),

        (100, -1)

    ]

    for chunk_size, chunk_overlap in invalid_parameters:

        with pytest.raises(ValueError):

            validate_parameters(

                chunk_size,

                chunk_overlap

            )


def test_deterministic_chunk_generation():

    blocks = [

        make_block(

            1,

            " ".join(

                f"word{i}"

                for i in range(50)

            )

        )

    ]

    first_result = chunk_document(

        blocks,

        chunk_size=10,

        chunk_overlap=2

    )

    second_result = chunk_document(

        blocks,

        chunk_size=10,

        chunk_overlap=2

    )

    assert first_result == second_result