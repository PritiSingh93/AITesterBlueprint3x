#!/usr/bin/env python3
"""Ingest the repository QA sources into an Upstash Vector index.

The index must be created with openai/text-embedding-3-small and raw text
embedding enabled. Credentials come only from environment variables.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import os
import sys
from pathlib import Path

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None

try:
    from upstash_vector import Index
    from upstash_vector.types import Data
except ImportError:
    Index = None
    Data = None

ROOT = Path(__file__).resolve().parents[2]
CSV_FILE = ROOT / "QABuddyAI_Data_Sources" / "03_TestCases_CSV_XLSX" / "VWO_2000_Test_Cases.csv"
PDF_FILE = ROOT / "QABuddyAI_Data_Sources" / "05_Company_Docs_PDF_MD" / "eCommerce_requirement_Document.pdf"


def clean_text(text: str) -> str:
    """Normalize known mojibake sequences in repository source files."""
    return text.replace("â€”", "—").replace("â€“", "–")


def chunks() -> list[dict]:
    items: list[dict] = []

    with CSV_FILE.open("r", encoding="utf-8-sig", newline="") as handle:
        for row_number, row in enumerate(csv.DictReader(handle), 1):
            text = clean_text("\n".join(
                f"{key}: {value}" for key, value in row.items() if value
            ))
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
            items.append({
                "id": f"testcase-{row.get('tc_id') or row_number}-{digest}",
                "data": text,
                "metadata": {
                    "source": "VWO_2000_Test_Cases.csv",
                    "source_type": "test_case",
                    "tc_id": row.get("tc_id", ""),
                    "jira_id": row.get("jira_id", ""),
                    "module": row.get("module", ""),
                    "priority": row.get("priority", ""),
                },
            })

    if PdfReader and PDF_FILE.exists():
        reader = PdfReader(str(PDF_FILE))
        for page_number, page in enumerate(reader.pages, 1):
            text = clean_text((page.extract_text() or "").strip())
            if not text:
                continue
            digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
            items.append({
                "id": f"requirements-page-{page_number}-{digest}",
                "data": f"eCommerce requirements - page {page_number}\n{text}",
                "metadata": {
                    "source": PDF_FILE.name,
                    "source_type": "prd",
                    "doc_kind": "PRD",
                    "module": "eCommerce",
                },
            })

    return items


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="Delete all existing vectors before ingestion")
    args = parser.parse_args()

    url = os.getenv("UPSTASH_VECTOR_REST_URL", "").strip()
    token = os.getenv("UPSTASH_VECTOR_REST_TOKEN", "").strip()
    if not url or not token:
        print("Set UPSTASH_VECTOR_REST_URL and UPSTASH_VECTOR_REST_TOKEN.", file=sys.stderr)
        return 2
    if Index is None or Data is None:
        print("Install dependencies with: pip install upstash-vector pypdf", file=sys.stderr)
        return 2

    vectors = chunks()
    if not vectors:
        print("No source data found.", file=sys.stderr)
        return 2

    index = Index(url=url, token=token)
    if args.reset:
        index.reset(all=True)
        print("Reset existing vectors", flush=True)

    for start in range(0, len(vectors), 100):
        batch = vectors[start:start + 100]
        index.upsert(vectors=[
            Data(
                id=item["id"],
                data=item["data"],
                metadata=item["metadata"],
            )
            for item in batch
        ])
        print(f"Upserted {min(start + len(batch), len(vectors))}/{len(vectors)}", flush=True)

    print(f"Ingestion complete: {len(vectors)} chunks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
