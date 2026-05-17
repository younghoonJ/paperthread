"""Typer CLI application for Research Butler.

Provides commands for ingesting papers, running analysis,
querying documents, managing reading state, and cleanup.
"""

import logging
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from research_butler.config import load_settings
from research_butler.reading.workflow import run_deep_reading_workflow
from research_butler.storage.metadata_db import MetadataDB
from research_butler.storage.vector_store import VectorStore
from research_butler.templates.vault_writer import write_paper_vault

app = typer.Typer(
    name="research-butler",
    help="Personal research assistant for deep paper reading and understanding.",
    no_args_is_help=True,
)
console = Console()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def _get_db() -> MetadataDB:
    """Create and return a MetadataDB instance using settings."""
    settings = load_settings()
    return MetadataDB(settings.paths.db)


def _get_vector_store() -> VectorStore:
    """Create and return a VectorStore instance using settings."""
    settings = load_settings()
    return VectorStore(settings.paths.vector, settings.vector.collection_name)


@app.command()
def ingest(
    pdf_path: Path = typer.Argument(..., help="Path to PDF file to ingest"),
) -> None:
    """Ingest a PDF paper and run deep reading analysis.

    Copies the PDF to permanent storage, extracts text, detects sections,
    creates embeddings, and generates reading artifacts via LLM agents.
    """
    if not pdf_path.exists():
        console.print(f"[red]Error:[/red] File not found: {pdf_path}")
        raise typer.Exit(code=1)

    if not pdf_path.suffix.lower() == ".pdf":
        console.print(f"[red]Error:[/red] Not a PDF file: {pdf_path}")
        raise typer.Exit(code=1)

    settings = load_settings()
    db = _get_db()
    vector_store = _get_vector_store()

    console.print(f"[bold]Ingesting:[/bold] {pdf_path.name}")
    console.print("This may take several minutes depending on paper length...\n")

    result = run_deep_reading_workflow(pdf_path, settings, db, vector_store)

    if not result.success:
        console.print(f"\n[red]Workflow failed at stage:[/red] {result.failed_stage}")
        console.print(f"[red]Error:[/red] {result.error_message}")
        raise typer.Exit(code=1)

    if result.error_message and "Duplicate" in result.error_message:
        console.print(f"[yellow]Document already exists:[/yellow] {result.document.title}")
        console.print(f"  ID: {result.document.id}")
        raise typer.Exit(code=0)

    # Write vault — extract content strings from ArtifactResult objects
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

    console.print(f"\n[green]Success![/green] Paper processed: {result.document.title}")
    console.print(f"  Document ID: {result.document.id}")
    console.print(f"  Vault path: {vault_path}")
    console.print(f"  Claims extracted: {len(result.claims)}")

    total = len(result.artifacts)
    published = sum(1 for r in result.artifacts.values() if r.status == "publish")
    low_conf = sum(1 for r in result.artifacts.values() if r.status == "low_confidence")
    suppressed = sum(1 for r in result.artifacts.values() if r.status == "suppressed")
    failed = sum(1 for r in result.artifacts.values() if r.status == "failed")

    console.print(f"  Artifacts: {published} published, {low_conf} low-confidence, "
                  f"{suppressed} suppressed, {failed} failed (of {total})")

    db.close()


@app.command()
def status(
    doc_id: str = typer.Option(None, "--doc-id", "-d", help="Document ID to check"),
) -> None:
    """Show processing status of documents."""
    db = _get_db()

    if doc_id:
        doc = db.get_document(doc_id)
        if not doc:
            console.print(f"[red]Document not found:[/red] {doc_id}")
            raise typer.Exit(code=1)

        console.print(f"[bold]{doc.title}[/bold]")
        console.print(f"  ID: {doc.id}")
        console.print(f"  Status: {doc.status}")
        console.print(f"  Imported: {doc.imported_at.strftime('%Y-%m-%d %H:%M')}")
        console.print(f"  Authors: {', '.join(doc.authors) if doc.authors else 'Unknown'}")
        console.print(f"  Hash: {doc.content_hash[:16]}...")
    else:
        documents = db.list_documents()
        if not documents:
            console.print("[dim]No documents found.[/dim]")
            raise typer.Exit(code=0)

        table = Table(title="Documents")
        table.add_column("ID", style="cyan", no_wrap=True)
        table.add_column("Title", max_width=40)
        table.add_column("Status", style="green")
        table.add_column("Imported")

        for doc in documents:
            table.add_row(
                doc.id[:12],
                doc.title[:40],
                doc.status,
                doc.imported_at.strftime("%Y-%m-%d"),
            )

        console.print(table)

    db.close()


@app.command()
def query(
    question: str = typer.Argument(..., help="Question to ask about papers"),
    doc_id: str = typer.Option(None, "--doc-id", "-d", help="Restrict to specific document"),
    top_k: int = typer.Option(5, "--top-k", "-k", help="Number of results"),
) -> None:
    """Query the knowledge base with a question.

    Searches indexed document chunks using semantic similarity
    and returns relevant passages.
    """
    vector_store = _get_vector_store()

    results = vector_store.query(
        query_text=question,
        document_id=doc_id,
        top_k=top_k,
    )

    if not results:
        console.print("[dim]No relevant passages found.[/dim]")
        raise typer.Exit(code=0)

    console.print(f"[bold]Query:[/bold] {question}\n")

    for i, result in enumerate(results, 1):
        distance = float(result.get("distance", 0))
        similarity = 1.0 - (distance / 2.0)
        metadata = result.get("metadata", {})
        text = str(result.get("text", ""))

        console.print(f"[cyan]--- Result {i} (similarity: {similarity:.3f}) ---[/cyan]")
        console.print(f"  Document: {metadata.get('document_id', 'unknown')}")
        console.print(f"  Section: {metadata.get('section_id', 'unknown')}")
        console.print(f"  {text[:300]}...")
        console.print()


@app.command()
def questions(
    doc_id: str = typer.Option(..., "--doc-id", "-d", help="Document ID"),
) -> None:
    """Show generated questions for a document."""
    db = _get_db()
    doc = db.get_document(doc_id)

    if not doc:
        console.print(f"[red]Document not found:[/red] {doc_id}")
        raise typer.Exit(code=1)

    reading_questions = db.get_questions(doc_id)

    if not reading_questions:
        console.print(f"[dim]No questions found for document {doc_id}.[/dim]")
        raise typer.Exit(code=0)

    console.print(f"[bold]Questions for:[/bold] {doc.title}\n")

    for q in reading_questions:
        status_icon = {"open": "[ ]", "answered": "[x]", "deferred": "[-]"}.get(q.status, "[ ]")
        console.print(f"  {status_icon} [{q.question_type}] {q.question}")

    db.close()


@app.command()
def delete(
    doc_id: str = typer.Option(..., "--doc-id", "-d", help="Document ID to delete"),
    force: bool = typer.Option(False, "--force", help="Skip grace period (permanent delete)"),
) -> None:
    """Delete a document (soft-delete with 7-day grace period by default)."""
    db = _get_db()
    doc = db.get_document(doc_id)

    if not doc:
        console.print(f"[red]Document not found:[/red] {doc_id}")
        raise typer.Exit(code=1)

    if force:
        confirm = typer.confirm(
            f"Permanently delete '{doc.title}' and all related data? This cannot be undone."
        )
        if not confirm:
            raise typer.Exit(code=0)

        db.backup()
        db.integrity_check()
        vector_store = _get_vector_store()
        vector_store.delete_document_chunks(doc_id)
        db.permanent_delete_document(doc_id)
        console.print(f"[red]Permanently deleted:[/red] {doc.title}")
    else:
        db.soft_delete_document(doc_id)
        vector_store = _get_vector_store()
        vector_store.mark_inactive(doc_id)
        console.print(f"[yellow]Soft-deleted:[/yellow] {doc.title}")
        console.print("  Will be permanently removed after 7 days via 'cleanup --trash'")

    db.close()


@app.command()
def cleanup(
    trash: bool = typer.Option(False, "--trash", help="Purge expired soft-deleted documents"),
) -> None:
    """Clean up expired trash and old data."""
    if not trash:
        console.print("Use --trash to purge expired soft-deleted documents.")
        raise typer.Exit(code=0)

    from datetime import datetime, timedelta

    settings = load_settings()
    db = _get_db()
    vector_store = _get_vector_store()
    grace_days = settings.trash_grace_period_days
    cutoff = datetime.now() - timedelta(days=grace_days)

    documents = db.list_documents(include_deleted=True)
    purge_candidates = [
        doc for doc in documents
        if doc.deleted_at and doc.deleted_at < cutoff
    ]

    if not purge_candidates:
        console.print("[dim]No expired documents to purge.[/dim]")
        raise typer.Exit(code=0)

    console.print(f"Found {len(purge_candidates)} document(s) to purge:\n")
    for doc in purge_candidates:
        console.print(f"  - {doc.title} (deleted {doc.deleted_at.strftime('%Y-%m-%d')})")

    confirm = typer.confirm("\nPermanently delete these documents?")
    if not confirm:
        raise typer.Exit(code=0)

    db.backup()
    db.integrity_check()

    for doc in purge_candidates:
        vector_store.delete_document_chunks(doc.id)
        db.permanent_delete_document(doc.id)
        console.print(f"  [red]Purged:[/red] {doc.title}")

    console.print(f"\n[green]Purged {len(purge_candidates)} document(s).[/green]")
    db.close()


if __name__ == "__main__":
    app()
