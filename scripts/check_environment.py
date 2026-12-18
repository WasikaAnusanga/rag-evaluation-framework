import sys
import os
from pathlib import Path
from importlib import import_module

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[1]

load_dotenv(ROOT_DIR / ".env")


REQUIRED_PACKAGES = {
    "NumPy": "numpy",
    "Pandas": "pandas",
    "SciPy": "scipy",
    "Scikit-learn": "sklearn",
    "Sentence Transformers": "sentence_transformers",
    "FAISS": "faiss",
    "Google GenAI": "google.genai",
    "Requests": "requests",
    "BeautifulSoup": "bs4",
    "Matplotlib": "matplotlib",
    "Seaborn": "seaborn",
    "Pytest": "pytest",
    "Streamlit": "streamlit",
    "PyYAML": "yaml",
    "Tenacity": "tenacity",
}


print("=" * 60)
print("RAG EVALUATION FRAMEWORK - ENVIRONMENT CHECK")
print("=" * 60)

print(f"\nPython version: {sys.version.split()[0]}")
print(f"Project directory: {ROOT_DIR}")

print("\nPACKAGE VALIDATION")
print("-" * 60)

failed_packages = []

for package_name, module_name in REQUIRED_PACKAGES.items():

    try:
        import_module(module_name)
        print(f"[PASS] {package_name}")

    except Exception as error:
        print(f"[FAIL] {package_name}: {error}")
        failed_packages.append(package_name)


print("\nENVIRONMENT VARIABLE VALIDATION")
print("-" * 60)

api_key = os.getenv("GEMINI_API_KEY")
model = os.getenv("GEMINI_MODEL")
embedding_model = os.getenv("EMBEDDING_MODEL")

api_key_valid = bool(
    api_key and api_key != "YOUR_GEMINI_API_KEY"
)

if api_key_valid:
    print("[PASS] Gemini API key configured")
else:
    print("[FAIL] Gemini API key missing or placeholder")

print(f"Gemini model: {model}")
print(f"Embedding model: {embedding_model}")


print("\nDIRECTORY VALIDATION")
print("-" * 60)

required_directories = [
    "data/raw",
    "data/processed",
    "data/evaluation",
    "notebooks",
    "src",
    "config",
    "artifacts/indexes",
    "artifacts/embeddings",
    "outputs/metrics",
    "outputs/predictions",
    "outputs/figures",
    "outputs/failure_analysis",
    "tests",
    "reports",
]

missing_directories = []

for directory in required_directories:

    if (ROOT_DIR / directory).is_dir():
        print(f"[PASS] {directory}")
    else:
        print(f"[FAIL] {directory}")
        missing_directories.append(directory)


print("\n" + "=" * 60)

if (
    not failed_packages
    and not missing_directories
    and api_key_valid
    and model
    and embedding_model
):
    print("ENVIRONMENT SETUP SUCCESSFUL")
    exit_code = 0

else:
    print("ENVIRONMENT SETUP INCOMPLETE")
    exit_code = 1

print("=" * 60)

sys.exit(exit_code)