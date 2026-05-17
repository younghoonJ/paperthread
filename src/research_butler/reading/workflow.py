"""Deep reading workflow orchestration.

Coordinates the full pipeline from PDF ingestion through claim extraction,
agent-based analysis with structured source packets, quality evaluation,
to vault output. Manages document status transitions and handles failures.
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from research_butler.agents.argument_agent import ArgumentAgent
from research_butler.agents.base import ClaudeCLIError, check_claude_cli
from research_butler.agents.concept_agent import ConceptAgent
from research_butler.agents.equation_agent import EquationAgent
from research_butler.agents.question_agent import QuestionAgent
from research_butler.agents.reading_guide_agent import ReadingGuideAgent
from research_butler.agents.section_explainer_agent import SectionExplainerAgent
from research_butler.agents.self_test_agent import SelfTestAgent
from research_butler.agents.summary_agent import SummaryAgent
from research_butler.config import Settings
from research_butler.evals.quality_scorer import QualityScore, evaluate_artifact
from research_butler.ingestion.pdf_loader import ingest_pdf
from research_butler.models import Document, PaperClaim, ReadingArtifact
from research_butler.parsing.chunker import chunk_sections
from research_butler.parsing.section_detector import detect_sections
from research_butler.reading.claim_extractor import extract_claims
from research_butler.reading.source_packet import build_sections_summary, build_source_packet
from research_butler.storage.metadata_db import MetadataDB
from research_butler.storage.vector_store import VectorStore

logger = logging.getLogger(__name__)


@dataclass
class ArtifactResult:
    """Result for a single artifact generation.

    Attributes:
        artifact_type: Type of artifact.
        content: Generated markdown content (empty if failed/suppressed).
        quality: Quality score if evaluation was run.
        status: publish, low_confidence, suppressed, skipped, or failed.
    """

    artifact_type: str
    content: str
    quality: QualityScore | None = None
    status: str = "publish"


@dataclass
class WorkflowResult:
    """Result of a deep reading workflow execution.

    Attributes:
        document: The processed document.
        success: Whether the workflow completed successfully.
        artifacts: Dictionary mapping artifact type to ArtifactResult.
        claims: Extracted paper claims.
        failed_stage: Name of the stage where failure occurred, if any.
        error_message: Error description if workflow failed.
    """

    document: Document
    success: bool
    artifacts: dict[str, ArtifactResult] = field(default_factory=dict)
    claims: list[PaperClaim] = field(default_factory=list)
    failed_stage: str | None = None
    error_message: str | None = None


def run_deep_reading_workflow(
    pdf_path: Path,
    settings: Settings,
    db: MetadataDB,
    vector_store: VectorStore,
) -> WorkflowResult:
    """Execute the full deep reading workflow for a PDF.

    Pipeline stages:
    1. Ingest PDF (copy, extract text with page spans, create document)
    2. Detect sections (with page range propagation)
    3. Chunk document (deterministic IDs)
    4. Index chunks in vector store
    5. Extract claims with evidence locators
    6. Build structured source packets
    7. Generate artifacts via LLM agents
    8. Evaluate artifact quality
    9. Write accepted artifacts to vault

    Parameters:
        pdf_path: Path to the input PDF file.
        settings: Application settings.
        db: Metadata database instance.
        vector_store: Vector store instance.

    Returns:
        WorkflowResult with document, status, and generated artifacts.
    """
    # Pre-flight: check Claude CLI availability
    try:
        check_claude_cli(settings.llm.command)
    except ClaudeCLIError as e:
        logger.error(f"Claude CLI check failed: {e}")
        return WorkflowResult(
            document=_make_failed_document(pdf_path),
            success=False,
            failed_stage="preflight",
            error_message=str(e),
        )

    # Stage 1: Ingest
    try:
        document, page_spans = ingest_pdf(pdf_path, settings.paths.raw, settings.paths.parsed)
    except (FileNotFoundError, ValueError) as e:
        logger.error(f"Ingestion failed: {e}")
        return WorkflowResult(
            document=_make_failed_document(pdf_path),
            success=False,
            failed_stage="ingest",
            error_message=str(e),
        )

    # Check for duplicate
    existing = db.get_document_by_hash(document.content_hash)
    if existing:
        logger.info(f"Document already exists: {existing.id} ({existing.title})")
        return WorkflowResult(
            document=existing,
            success=True,
            failed_stage=None,
            error_message="Duplicate document (same content_hash)",
        )

    db.insert_document(document)

    # Stage 2: Detect sections with page spans
    try:
        parsed_text = (settings.paths.parsed / f"{document.id}.txt").read_text(encoding="utf-8")
        sections = detect_sections(parsed_text, document.id, page_spans)
        db.insert_sections(sections)
        db.update_document_status(document.id, "sectioned")
    except Exception as e:
        db.update_document_status(document.id, "failed")
        logger.error(f"Section detection failed: {e}")
        return WorkflowResult(
            document=document, success=False,
            failed_stage="section_detection", error_message=str(e),
        )

    # Stage 3: Chunk
    try:
        chunks = chunk_sections(sections, document.id, settings.chunking)
        db.insert_chunks(chunks)
        db.update_document_status(document.id, "chunked")
    except Exception as e:
        db.update_document_status(document.id, "failed")
        logger.error(f"Chunking failed: {e}")
        return WorkflowResult(
            document=document, success=False,
            failed_stage="chunking", error_message=str(e),
        )

    # Stage 4: Index
    try:
        vector_store.index_chunks(chunks)
        db.update_document_status(document.id, "indexed")
    except Exception as e:
        db.update_document_status(document.id, "failed")
        logger.error(f"Indexing failed: {e}")
        return WorkflowResult(
            document=document, success=False,
            failed_stage="indexing", error_message=str(e),
        )

    # Stage 5: Extract claims
    claims = extract_claims(sections, chunks, document.id)
    logger.info(f"Extracted {len(claims)} claims")

    # Stage 6: Build source packets
    source_packet = build_source_packet(sections, chunks, claims)
    sections_summary = build_sections_summary(sections, claims)

    # Stage 7 & 8: Generate and evaluate artifacts
    llm_cfg = settings.llm
    lang = settings.output_language
    agent_sequence = [
        ("summary", SummaryAgent(llm_cfg, lang), "summarized"),
        ("reading_guide", ReadingGuideAgent(llm_cfg, lang), "guided"),
        ("section_notes", SectionExplainerAgent(llm_cfg, lang), "explained"),
        ("concepts", ConceptAgent(llm_cfg, lang), "explained"),
        ("equations", EquationAgent(llm_cfg, lang), "explained"),
        ("argument_map", ArgumentAgent(llm_cfg, lang), "explained"),
        ("questions", QuestionAgent(llm_cfg, lang), "questioned"),
        ("self_test", SelfTestAgent(llm_cfg, lang), "self_tested"),
    ]

    artifact_results: dict[str, ArtifactResult] = {}
    last_successful_status = "indexed"

    for artifact_type, agent, status_on_success in agent_sequence:
        try:
            content = agent.run(source_packet, sections_summary)

            # Quality gate
            quality = evaluate_artifact(
                artifact_text=content,
                artifact_type=artifact_type,
                document_id=document.id,
                vector_store=vector_store,
                config=settings.quality,
            )

            artifact_result = ArtifactResult(
                artifact_type=artifact_type,
                content=content,
                quality=quality,
                status=quality.publish_decision,
            )

            # Store artifact metadata with actual vault path
            from research_butler.templates.vault_writer import slugify
            paper_slug = slugify(document.title)
            artifact_path = f"vault/papers/{paper_slug}/{artifact_type}.md"
            artifact_record = ReadingArtifact(
                id=uuid4().hex[:16],
                document_id=document.id,
                artifact_type=artifact_type,
                path=artifact_path,
                created_at=datetime.now(),
                model_name="claude_cli",
                prompt_version=agent.prompt_version,
            )
            db.insert_artifact(artifact_record)

            # Suppress low-quality artifacts
            if quality.publish_decision == "suppressed":
                artifact_result.content = _build_diagnostic_artifact(
                    artifact_type, sections, claims
                )
                logger.warning(
                    f"Artifact '{artifact_type}' suppressed (score={quality.overall_score:.2f})"
                )

            artifact_results[artifact_type] = artifact_result
            last_successful_status = status_on_success
            db.update_document_status(document.id, status_on_success)

        except ClaudeCLIError as e:
            logger.error(f"Agent '{agent.agent_name}' failed: {e}")
            artifact_results[artifact_type] = ArtifactResult(
                artifact_type=artifact_type,
                content="",
                status="failed",
            )
            continue

    # Determine final status
    completed_count = sum(1 for r in artifact_results.values() if r.status != "failed")
    if completed_count == len(agent_sequence):
        db.update_document_status(document.id, "written")
        document.status = "written"
    elif completed_count == 0:
        db.update_document_status(document.id, "failed")
        document.status = "failed"
        return WorkflowResult(
            document=document, success=False, artifacts=artifact_results,
            claims=claims, failed_stage="all_agents",
            error_message="All agents failed",
        )
    else:
        document.status = last_successful_status

    return WorkflowResult(
        document=document,
        success=True,
        artifacts=artifact_results,
        claims=claims,
    )


def _make_failed_document(pdf_path: Path) -> Document:
    """Create a placeholder document for early failures.

    Parameters:
        pdf_path: Source PDF path.

    Returns:
        Document instance with failed status.
    """
    return Document(
        id="",
        source_type="pdf",
        title=pdf_path.stem,
        authors=[],
        source_path=str(pdf_path),
        source_url=None,
        content_hash="",
        imported_at=datetime.now(),
        status="failed",
    )


def _build_diagnostic_artifact(
    artifact_type: str,
    sections: list,
    claims: list[PaperClaim],
) -> str:
    """Build a diagnostic artifact when quality is too low.

    Contains source extracts, section outline, and unanswered questions
    instead of generated analysis.

    Parameters:
        artifact_type: Type of the suppressed artifact.
        sections: Document sections.
        claims: Extracted claims.

    Returns:
        Diagnostic markdown content.
    """
    lines: list[str] = []
    lines.append(f"# {artifact_type.replace('_', ' ').title()} (Diagnostic)")
    lines.append("")
    lines.append("> This artifact was suppressed due to low quality score.")
    lines.append("> Below is raw source material for manual review.")
    lines.append("")
    lines.append("## Section Outline")
    for section in sections:
        lines.append(f"- {section.title} (p.{section.page_start}–{section.page_end})")
    lines.append("")
    lines.append("## Extracted Claims")
    for claim in claims[:20]:
        lines.append(f"- [{claim.support_mode}] {claim.claim_text[:100]}")
    lines.append("")
    lines.append("## Unresolved Questions")
    lines.append("- Manual review required for this artifact type.")
    return "\n".join(lines)
