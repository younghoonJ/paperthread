#!/usr/bin/env python3
"""Smoke test script for PaperThread paper ingestion.

Usage:
    scripts/smoke_ingest.py path/to/paper.pdf

Runs the full ingest pipeline and prints results.
Does NOT require Claude CLI for structural pipeline validation —
will report agent failures but still verify parsing/indexing/vault output.
"""

import sys
from pathlib import Path

# Ensure src is importable when running as script
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from paperthread.config import load_settings
from paperthread.reading.workflow import run_deep_reading_workflow
from paperthread.storage.metadata_db import MetadataDB
from paperthread.storage.vector_store import VectorStore
from paperthread.templates.vault_writer import write_paper_vault


def main() -> int:
    """Run smoke ingestion test.

    Returns:
        Exit code: 0 on success, 1 on failure.
    """
    if len(sys.argv) < 2:
        print("Usage: scripts/smoke_ingest.py <path-to-pdf>")
        return 1

    pdf_path = Path(sys.argv[1])
    if not pdf_path.exists():
        print(f"ERROR: File not found: {pdf_path}")
        return 1

    if pdf_path.suffix.lower() != ".pdf":
        print(f"ERROR: Not a PDF file: {pdf_path}")
        return 1

    print(f"[smoke] Ingesting: {pdf_path.name}")
    print(f"[smoke] File size: {pdf_path.stat().st_size / 1024:.1f} KB")
    print()

    settings = load_settings()
    db = MetadataDB(settings.paths.db)
    vector_store = VectorStore(settings.paths.vector, settings.vector.collection_name)

    result = run_deep_reading_workflow(pdf_path, settings, db, vector_store)

    print(f"[smoke] Document ID: {result.document.id}")
    print(f"[smoke] Title: {result.document.title}")
    print(f"[smoke] Status: {result.document.status}")
    print(f"[smoke] Success: {result.success}")
    print(f"[smoke] Claims extracted: {len(result.claims)}")
    print()

    if not result.success:
        print(f"[smoke] FAILED at stage: {result.failed_stage}")
        print(f"[smoke] Error: {result.error_message}")
        db.close()
        return 1

    # Print artifact statuses
    print("[smoke] Artifact results:")
    for atype, ar in result.artifacts.items():
        quality_info = ""
        if ar.quality:
            quality_info = f" (score={ar.quality.overall_score:.2f})"
        print(f"  {atype:20s} -> {ar.status}{quality_info}")

    # Write vault
    vault_artifacts = {
        atype: ar.content
        for atype, ar in result.artifacts.items()
        if ar.content and ar.status != "failed"
    }
    vault_path = write_paper_vault(
        document=result.document,
        artifacts=vault_artifacts,
        vault_dir=settings.paths.vault,
    )
    print(f"\n[smoke] Vault written: {vault_path}")

    # Smoke query test
    print("\n[smoke] Query test: 'main contribution'")
    query_results = vector_store.query(
        query_text="main contribution",
        document_id=result.document.id,
        top_k=3,
    )
    if query_results:
        for i, qr in enumerate(query_results, 1):
            dist = float(qr.get("distance", 0))
            sim = 1.0 - (dist / 2.0)
            text_preview = str(qr.get("text", ""))[:80]
            print(f"  [{i}] sim={sim:.3f} | {text_preview}...")
    else:
        print("  (no results)")

    # Summary
    print("\n[smoke] === SUMMARY ===")
    published = sum(1 for r in result.artifacts.values() if r.status == "publish")
    low_conf = sum(1 for r in result.artifacts.values() if r.status == "low_confidence")
    suppressed = sum(1 for r in result.artifacts.values() if r.status == "suppressed")
    failed = sum(1 for r in result.artifacts.values() if r.status == "failed")
    print(f"  Published: {published}, Low-confidence: {low_conf}, "
          f"Suppressed: {suppressed}, Failed: {failed}")
    print(f"  Total claims: {len(result.claims)}")
    print(f"  Vector store entries: {vector_store.count}")

    db.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
