import hashlib
import json
import re
import time

from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import requests
import yaml

from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


ROOT_DIR = Path(__file__).resolve().parents[1]

CONFIG_PATH = ROOT_DIR / "config/document_sources.yaml"


def load_source_config():
    """Load document source configuration."""

    with open(CONFIG_PATH, "r", encoding="utf-8") as file:
        return yaml.safe_load(file)


def build_document_catalog(config):
    """Generate the complete document source catalog."""

    catalog = []

    base_url = config["collection"]["base_url"]

    for version in config["versions"]:

        version_id = version.replace(".", "")

        for module in config["modules"]:

            document_id = (
                f"py{version_id}_{module['name']}"
            )

            source_url = (
                f"{base_url}/{version}/{module['path']}"
            )

            catalog.append({
                "document_id": document_id,
                "module": module["name"],
                "topic": module["topic"],
                "python_version": version,
                "source_url": source_url,
                "publisher": config["collection"]["publisher"],
                "language": config["collection"]["language"],
                "format": config["collection"]["format"],
                "filename": f"{document_id}.html"
            })

    return catalog


def create_http_session(max_retries):
    """Create a requests session with automatic retries."""

    retry_strategy = Retry(
        total=max_retries,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"],
        respect_retry_after_header=True
    )

    adapter = HTTPAdapter(
        max_retries=retry_strategy
    )

    session = requests.Session()

    session.mount("https://", adapter)

    session.headers.update({
        "User-Agent": (
            "Educational-RAG-Evaluation-Project/1.0"
        )
    })

    return session


def calculate_sha256(content):
    """Generate a SHA-256 checksum."""

    return hashlib.sha256(content).hexdigest()


def validate_html(content, document, minimum_size):
    """Validate downloaded HTML and its document version."""

    if len(content) < minimum_size:
        raise ValueError(
            f"Document is too small: "
            f"{document['document_id']}"
        )

    soup = BeautifulSoup(content, "lxml")

    if soup.title is None:
        raise ValueError("HTML title not found.")

    title = soup.title.get_text(
        " ", strip=True
    )

    version_pattern = (
        r"Python\s+"
        + re.escape(document["python_version"])
        + r"(?:\.\d+)?\b"
    )

    if not re.search(version_pattern, title):
        raise ValueError(
            f"Unexpected document version: {title}"
        )

    main_content = soup.select_one("div.body")

    if main_content is None:
        main_content = soup.select_one("main")

    if main_content is None:
        raise ValueError(
            "Main documentation content not found."
        )

    if main_content.find("h1") is None:
        raise ValueError(
            "Main document heading not found."
        )

    if len(main_content.get_text(strip=True)) < 1000:
        raise ValueError(
            "Insufficient documentation content."
        )

    return title


def download_document(
    session,
    document,
    download_config
):
    """Download and validate one public document."""

    response = session.get(
        document["source_url"],
        timeout=download_config["timeout_seconds"]
    )

    response.raise_for_status()

    if "text/html" not in response.headers.get(
        "Content-Type", ""
    ).lower():
        raise ValueError(
            "Unexpected response content type."
        )

    expected_url = urlparse(document["source_url"])
    actual_url = urlparse(response.url)

    if (
        actual_url.scheme != expected_url.scheme
        or actual_url.netloc != expected_url.netloc
        or actual_url.path != expected_url.path
    ):
        raise ValueError(
            f"Unexpected redirect: {response.url}"
        )

    content = response.content

    title = validate_html(
        content,
        document,
        download_config["minimum_file_size_bytes"]
    )

    output_directory = ROOT_DIR / (
        download_config["output_directory"]
    )

    output_path = output_directory / document["filename"]

    metadata = {
        **document,
        "title": title,
        "final_url": response.url,
        "raw_path": output_path.relative_to(
            ROOT_DIR
        ).as_posix(),
        "downloaded_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "http_status": response.status_code,
        "size_bytes": len(content),
        "sha256": calculate_sha256(content)
    }

    return metadata, content


def save_manifest(manifest, manifest_path):
    """Save document collection metadata."""

    manifest_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        manifest_path,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            manifest,
            file,
            indent=4,
            ensure_ascii=False
        )


def validate_existing_collection(
    manifest_path,
    catalog,
    config
):
    """Verify that an existing collection is unchanged."""

    with open(
        manifest_path,
        "r",
        encoding="utf-8"
    ) as file:

        manifest = json.load(file)

    documents = manifest["documents"]

    expected_ids = {
        document["document_id"]
        for document in catalog
    }

    existing_ids = {
        document["document_id"]
        for document in documents
    }

    if (
        expected_ids != existing_ids
        or len(documents) != len(catalog)
    ):
        raise ValueError(
            "Existing document catalog does not "
            "match the source configuration."
        )

    catalog_by_id = {
        document["document_id"]: document
        for document in catalog
    }

    for document in documents:

        expected = catalog_by_id[
            document["document_id"]
        ]

        if (
            document["source_url"]
            != expected["source_url"]
            or document["python_version"]
            != expected["python_version"]
        ):
            raise ValueError(
                f"Source metadata mismatch: "
                f"{document['document_id']}"
            )

        file_path = ROOT_DIR / document["raw_path"]

        if not file_path.exists():
            raise FileNotFoundError(file_path)

        content = file_path.read_bytes()

        actual_hash = calculate_sha256(content)

        if actual_hash != document["sha256"]:
            raise ValueError(
                f"Checksum mismatch: "
                f"{document['document_id']}"
            )

        if len(content) != document["size_bytes"]:
            raise ValueError(
                f"File size mismatch: "
                f"{document['document_id']}"
            )

        validate_html(
            content,
            document,
            config["download"][
                "minimum_file_size_bytes"
            ]
        )

    return manifest


def collect_documents():
    """Execute the complete collection pipeline."""

    config = load_source_config()

    catalog = build_document_catalog(config)

    download_config = config["download"]

    output_directory = ROOT_DIR / (
        download_config["output_directory"]
    )

    manifest_path = ROOT_DIR / (
        download_config["manifest_file"]
    )

    output_directory.mkdir(
        parents=True,
        exist_ok=True
    )

    expected_count = download_config[
        "expected_document_count"
    ]

    if len(catalog) != expected_count:
        raise ValueError(
            "Unexpected document catalog size."
        )

    print("=" * 65)
    print("PUBLIC DOCUMENT COLLECTION")
    print("=" * 65)

    if manifest_path.exists():

        print("\nExisting collection detected.")
        print("Validating saved documents...\n")

        manifest = validate_existing_collection(
            manifest_path,
            catalog,
            config
        )

        for document in manifest["documents"]:
            print(
                f"[VERIFIED] "
                f"{document['document_id']}"
            )

        print("\nExisting collection is valid.")

        return manifest

    print(f"\nDocuments to collect: {len(catalog)}\n")

    downloaded_documents = []

    with create_http_session(
        download_config["max_retries"]
    ) as session:

        for index, document in enumerate(
            catalog, start=1
        ):

            print(
                f"[{index}/{len(catalog)}] "
                f"Downloading "
                f"{document['document_id']}..."
            )

            metadata, content = download_document(
                session,
                document,
                download_config
            )

            downloaded_documents.append(
                (metadata, content)
            )

            print(
                f"  [SUCCESS] "
                f"{metadata['size_bytes']:,} bytes"
            )

            time.sleep(
                download_config["delay_seconds"]
            )

    # Save files only after all downloads pass validation.

    documents = []

    for metadata, content in downloaded_documents:

        file_path = ROOT_DIR / metadata["raw_path"]

        file_path.write_bytes(content)

        documents.append(metadata)

    manifest = {
        "collection_name": config["collection"]["name"],
        "publisher": config["collection"]["publisher"],
        "created_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "total_documents": len(documents),
        "python_versions": config["versions"],
        "total_size_bytes": sum(
            document["size_bytes"]
            for document in documents
        ),
        "documents": documents
    }

    save_manifest(
        manifest,
        manifest_path
    )

    return manifest