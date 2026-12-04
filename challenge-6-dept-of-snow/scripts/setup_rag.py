#!/usr/bin/env python3
"""Setup Vertex AI RAG Corpus for Alaska Department of Snow (ADS) Policies.

This script creates an ADS Policy RAG Corpus in us-central1 and uploads
all policy and procedure documents from data/ads_policies/.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Resolve project root and package directories
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
ENV_PATH = PROJECT_ROOT / "challenge_6_dept_of_snow" / ".env"
DATA_DIR = PROJECT_ROOT / "data" / "ads_policies"

# Load environment configuration (override=True ensures settings in .env take precedence over shell env)
load_dotenv(dotenv_path=ENV_PATH, override=True)

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "").strip()
LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1").strip()

# Vertex AI RAG Service is only supported in regional locations (e.g. us-central1), NOT 'global'
if not LOCATION or LOCATION.lower() == "global":
    LOCATION = "us-central1"
os.environ["GOOGLE_CLOUD_LOCATION"] = LOCATION

CORPUS_DISPLAY_NAME = "ADS Policy RAG Corpus"
CORPUS_DESCRIPTION = (
    "Alaska Department of Snow (ADS) official winter operations policies, "
    "emergency clearance tiers, chemical de-icing SOPs, and interagency rescue protocols."
)


def main() -> int:
    print("=" * 80)
    print(" Alaska Department of Snow (ADS) - Vertex AI RAG Corpus Provisioning")
    print("=" * 80)

    # Validate configuration
    if not PROJECT_ID or PROJECT_ID == "YOUR_LAB_PROJECT_ID":
        print("\n[!] Configuration Error: Active Google Cloud Project ID is not configured.")
        print(f"    Current value in {ENV_PATH}: '{PROJECT_ID}'")
        print("\nTo resolve:")
        print(f"  1. Open {ENV_PATH}")
        print("  2. Set GOOGLE_CLOUD_PROJECT=<YOUR_ACTIVE_GCP_PROJECT_ID>")
        print("  3. Re-run this script: python scripts/setup_rag.py\n")
        return 1

    print(f"\n[+] Google Cloud Project : {PROJECT_ID}")
    print(f"[+] Vertex AI Location   : {LOCATION}")
    print(f"[+] Policies Directory   : {DATA_DIR}")

    # Verify data directory and documents
    if not DATA_DIR.exists():
        print(f"\n[X] Error: Data directory not found at {DATA_DIR}")
        return 1

    markdown_files = sorted(list(DATA_DIR.glob("*.md")))
    if not markdown_files:
        print(f"\n[X] Error: No markdown policy files found in {DATA_DIR}")
        return 1

    print(f"[+] Found {len(markdown_files)} policy documents to ingest:")
    for f in markdown_files:
        print(f"    - {f.name} ({f.stat().st_size:,} bytes)")

    # Lazy import of vertexai to allow fast config validation
    try:
        import vertexai
        from vertexai import rag
    except ImportError as e:
        print(f"\n[X] Error importing vertexai.rag: {e}")
        print("    Ensure your virtual environment is active: source .venv/bin/activate")
        return 1

    # Initialize Vertex AI SDK
    print("\n[+] Initializing Vertex AI SDK...")
    vertexai.init(project=PROJECT_ID, location=LOCATION)

    # Create RAG Corpus
    print(f"[+] Creating RAG Corpus '{CORPUS_DISPLAY_NAME}' in {LOCATION}...")
    corpus = None
    try:
        corpus = rag.create_corpus(
            display_name=CORPUS_DISPLAY_NAME,
            description=CORPUS_DESCRIPTION,
        )
    except Exception as e:
        err_msg = str(e)
        if "Serverless mode" in err_msg or "Spanner mode" in err_msg:
            print("\n[!] Spanner mode capacity restriction detected for this GCP project.")
            print(f"[+] Switching RAG Engine in {LOCATION} to Serverless mode...")
            try:
                from vertexai.preview import rag as prag
                config_name = f"projects/{PROJECT_ID}/locations/{LOCATION}/ragEngineConfig"
                engine_cfg = prag.RagEngineConfig(
                    name=config_name,
                    rag_managed_db_config=prag.RagManagedDbConfig(mode=prag.Serverless()),
                )
                prag.update_rag_engine_config(rag_engine_config=engine_cfg)
                print("[✓] RAG Engine switched to Serverless mode successfully.")
                print(f"[+] Retrying RAG Corpus creation in Serverless mode...")
                corpus = rag.create_corpus(
                    display_name=CORPUS_DISPLAY_NAME,
                    description=CORPUS_DESCRIPTION,
                )
            except Exception as switch_err:
                print(f"\n[X] Failed during Serverless mode switch or retry: {switch_err}")
                return 1
        else:
            print(f"\n[X] Failed to create RAG Corpus: {e}")
            return 1

    corpus_resource_id = corpus.name
    print(f"[✓] RAG Corpus successfully created!")
    print(f"    Resource ID: {corpus_resource_id}")

    # Upload each policy document
    print("\n[+] Ingesting policy documents into RAG corpus...")
    upload_success_count = 0
    for md_file in markdown_files:
        print(f"    --> Uploading {md_file.name}...")
        try:
            rag_file = rag.upload_file(
                corpus_name=corpus_resource_id,
                path=str(md_file),
                display_name=md_file.name,
                description=f"ADS Policy Document: {md_file.stem}",
            )
            print(f"        Uploaded successfully: {rag_file.name}")
            upload_success_count += 1
        except Exception as e:
            print(f"        [!] Error uploading {md_file.name}: {e}")

    print("\n" + "=" * 80)
    print(" RAG PROVISIONING COMPLETE")
    print("=" * 80)
    print(f"Uploaded {upload_success_count}/{len(markdown_files)} files successfully.")
    print("\nRAG Corpus Resource ID:")
    print(f"  {corpus_resource_id}")
    print("\nNext Step:")
    print(f"  Update {ENV_PATH} with this corpus ID:")
    print(f"  RAG_CORPUS_ID={corpus_resource_id}")
    print("=" * 80 + "\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
