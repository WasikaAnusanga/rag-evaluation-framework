import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT_DIR))


from src.document_collection import collect_documents


def main():

    try:

        manifest = collect_documents()

    except Exception as error:

        print(f"\n[ERROR] {error}")
        return 1

    print("\n" + "=" * 65)
    print("DOCUMENT COLLECTION SUMMARY")
    print("=" * 65)

    print(
        f"Collection: "
        f"{manifest['collection_name']}"
    )

    print(
        f"Publisher: "
        f"{manifest['publisher']}"
    )

    print(
        f"Total documents: "
        f"{manifest['total_documents']}"
    )

    print(
        f"Python versions: "
        f"{', '.join(manifest['python_versions'])}"
    )

    print(
        f"Total size: "
        f"{manifest['total_size_bytes'] / 1024:.2f} KB"
    )

    print("\nDOCUMENT DISTRIBUTION")

    for version in manifest["python_versions"]:

        count = sum(
            document["python_version"] == version
            for document in manifest["documents"]
        )

        print(f"Python {version}: {count} documents")

    print("\nManifest: data/raw/manifest.json")

    print("\n" + "=" * 65)
    print("DOCUMENT COLLECTION SUCCESSFUL")
    print("=" * 65)

    return 0


if __name__ == "__main__":
    sys.exit(main())