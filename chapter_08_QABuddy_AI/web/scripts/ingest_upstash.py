#!/usr/bin/env python3
"""Ingest the repository QA sources into an Upstash Vector index.

The index must be created with openai/text-embedding-3-small and raw text
embedding enabled. Credentials come only from environment variables.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

try:
    from pypdf import PdfReader
except ImportError:
    PdfReader = None

ROOT = Path(__file__).resolve().parents[2]
CSV_FILE = ROOT / "QABuddyAI_Data_Sources" / "03_TestCases_CSV_XLSX" / "VWO_2000_Test_Cases.csv"
PDF_FILE = ROOT / "QABuddyAI_Data_Sources" / "05_Company_Docs_PDF_MD" / "eCommerce_requirement_Document.pdf"


def upstash_post(url: str, token: str, path: str, body: object) -> dict:
    request = urllib.request.Request(
        url.rstrip("/") + path,
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            payload = json.loads(response.read().decode("utf-8") or "{}")
            return payload
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Upstash {path} failed ({exc.code}): {detail[:500]}") from exc


def chunks() -> list[dict]:
    items: list[dict] = []

    with CSV_FILE.open("r", encoding="utf-8-sig", newline="") as handle:
        for row_number, row in enumerate(csv.DictReader(handle), 1):
            text = "\n".join(
                f"{key}: {value}" for key, value in row.items() if value
            )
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
            text = (page.extract_text() or "").strip()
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
    url = os.getenv("UPSTASH_VECTOR_REST_URL", "").strip()
    token = os.getenv("UPSTASH_VECTOR_REST_TOKEN", "").strip()
    if not url or not token:
        print("Set UPSTASH_VECTOR_REST_URL and UPSTASH_VECTOR_REST_TOKEN.", file=sys.stderr)
        return 2

    vectors = chunks()
    if not vectors:
        print("No source data found.", file=sys.stderr)
        return 2

    for start in range(0, len(vectors), 100):
        batch = vectors[start:start + 100]
        upstash_post(url, token, "/upsert", batch)
        print(f"Upserted {min(start + len(batch), len(vectors))}/{len(vectors)}", flush=True)

    print(f"Ingestion complete: {len(vectors)} chunks")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
