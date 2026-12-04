#!/usr/bin/env python3
"""Switch Vertex AI RAG Engine backend to Serverless mode for the project.

This resolves Spanner capacity restrictions in us-central1 for new projects.
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
ENV_PATH = PROJECT_ROOT / "challenge_6_dept_of_snow" / ".env"

load_dotenv(dotenv_path=ENV_PATH, override=True)

PROJECT_ID = os.getenv("GOOGLE_CLOUD_PROJECT", "").strip()
LOCATION = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1").strip()
if not LOCATION or LOCATION.lower() == "global":
    LOCATION = "us-central1"


def main() -> int:
    if not PROJECT_ID or PROJECT_ID == "YOUR_LAB_PROJECT_ID":
        print(f"[X] Error: Set GOOGLE_CLOUD_PROJECT in {ENV_PATH} first.")
        return 1

    print("=" * 80)
    print(" Switching Vertex AI RAG Engine to Serverless Mode")
    print("=" * 80)
    print(f"[+] Project : {PROJECT_ID}")
    print(f"[+] Region  : {LOCATION}")

    try:
        import vertexai
        from vertexai.preview import rag as prag
    except ImportError as e:
        print(f"[X] Import error: {e}")
        return 1

    vertexai.init(project=PROJECT_ID, location=LOCATION)

    config_name = f"projects/{PROJECT_ID}/locations/{LOCATION}/ragEngineConfig"
    print(f"[+] Updating {config_name} ...")

    try:
        engine_cfg = prag.RagEngineConfig(
            name=config_name,
            rag_managed_db_config=prag.RagManagedDbConfig(mode=prag.Serverless()),
        )
        prag.update_rag_engine_config(rag_engine_config=engine_cfg)
        print("[✓] RAG Engine backend successfully switched to Serverless mode!")
        print("\nYou can now run: python scripts/setup_rag.py\n")
        return 0
    except Exception as e:
        print(f"[X] Failed to switch RAG Engine mode: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
