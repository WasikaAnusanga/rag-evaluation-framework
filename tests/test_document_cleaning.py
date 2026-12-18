from src.document_cleaning import (
    normalize_text,
    extract_main_content,
    extract_document_blocks
)


METADATA = {
    "document_id": "test_document",
    "module": "test_module",
    "python_version": "3.14",
    "title": "Test Documentation",
    "source_url": "https://example.com/test.html"
}


def test_normalize_text():

    text = "  Python \n is   useful.  "

    assert normalize_text(text) == (
        "Python is useful."
    )


def test_navigation_removal():

    html = """
    <html>
        <body>
            <nav>Unwanted navigation</nav>

            <div class="body">
                <section id="intro">
                    <h1>Introduction</h1>
                    <p>Useful documentation.</p>
                    <script>Unwanted script</script>
                    <nav>Unwanted menu</nav>
                </section>
            </div>
        </body>
    </html>
    """

    main = extract_main_content(html)

    blocks = extract_document_blocks(
        main,
        METADATA
    )

    text = " ".join(
        block["text"]
        for block in blocks
    )

    assert "Useful documentation." in text

    assert "Unwanted navigation" not in text

    assert "Unwanted script" not in text

    assert "Unwanted menu" not in text


def test_code_indentation_preservation():

    html = """
    <div class="body">
        <section id="example">
            <h1>Example</h1>
            <pre>def example():
    return 42</pre>
        </section>
    </div>
    """

    main = extract_main_content(html)

    blocks = extract_document_blocks(
        main,
        METADATA
    )

    code_blocks = [
        block
        for block in blocks
        if block["block_type"] == "code"
    ]

    assert len(code_blocks) == 1

    assert code_blocks[0]["text"] == (
        "def example():\n    return 42"
    )


def test_heading_hierarchy():

    html = """
    <div class="body">
        <section id="main">
            <h1>Main Heading</h1>

            <section id="sub">
                <h2>Subheading</h2>

                <p>Technical explanation.</p>
            </section>
        </section>
    </div>
    """

    main = extract_main_content(html)

    blocks = extract_document_blocks(
        main,
        METADATA
    )

    paragraph = next(
        block
        for block in blocks
        if block["block_type"] == "paragraph"
    )

    assert paragraph["heading_path"] == [
        "Main Heading",
        "Subheading"
    ]

    assert paragraph["source_anchor"] == "sub"


def test_api_signature_and_citation():

    html = """
    <div class="body">
        <section id="functions">

            <h1>Functions</h1>

            <dl>
                <dt id="example.function">
                    <code>function(x)</code>
                </dt>

                <dd>
                    <p>Returns the input.</p>
                </dd>
            </dl>

        </section>
    </div>
    """

    main = extract_main_content(html)

    blocks = extract_document_blocks(
        main,
        METADATA
    )

    signature = next(
        block
        for block in blocks
        if block["block_type"] == "signature"
    )

    paragraph = next(
        block
        for block in blocks
        if block["block_type"] == "paragraph"
    )

    assert signature["text"] == "function(x)"

    assert paragraph["api_definition"] == (
        "function(x)"
    )

    assert paragraph["citation_url"] == (
        "https://example.com/test.html"
        "#example.function"
    )


def test_version_notice_preservation():

    html = """
    <div class="body">

        <h1>Test Module</h1>

        <div class="versionchanged">
            <p>Changed in version 3.14.</p>
        </div>

    </div>
    """

    main = extract_main_content(html)

    blocks = extract_document_blocks(
        main,
        METADATA
    )

    notices = [
        block
        for block in blocks
        if block["block_type"] == "notice"
    ]

    assert len(notices) == 1

    assert notices[0]["text"] == (
        "Changed in version 3.14."
    )

    assert notices[0]["python_version"] == "3.14"