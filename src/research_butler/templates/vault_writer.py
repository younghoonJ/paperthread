"""Markdown vault writer for Research Butler.

Generates Obsidian-compatible markdown files in the vault directory.
Uses managed blocks to separate auto-generated content from user notes.
"""

import logging
import re
from datetime import datetime
from pathlib import Path

from research_butler.models import Document

logger = logging.getLogger(__name__)

MANAGED_BLOCK_START = '<!-- rb:managed:start artifact={artifact_type} prompt_version={version} -->'
MANAGED_BLOCK_END = '<!-- rb:managed:end -->'


def slugify(title: str) -> str:
    """Convert a title to a filesystem-safe slug.

    Parameters:
        title: Document title.

    Returns:
        Lowercase slug with special characters removed.
    """
    slug = title.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_]+", "-", slug)
    slug = re.sub(r"-+", "-", slug)
    return slug[:80].strip("-")


def write_paper_vault(
    document: Document,
    artifacts: dict[str, str],
    vault_dir: Path,
    prompt_version: str = "v1",
) -> Path:
    """Write all artifacts for a document to the vault.

    Creates a paper directory with index.md and individual artifact files.
    Uses managed blocks so regeneration does not overwrite user notes.

    Parameters:
        document: The source document.
        artifacts: Dictionary mapping artifact_type to markdown content.
        vault_dir: Root vault directory for papers.
        prompt_version: Current prompt version string.

    Returns:
        Path to the created paper directory.
    """
    paper_slug = slugify(document.title)
    paper_dir = vault_dir / paper_slug
    paper_dir.mkdir(parents=True, exist_ok=True)

    # Write index.md
    _write_index(document, paper_dir, artifacts)

    # Write each artifact
    artifact_files = {
        "summary": "summary.md",
        "reading_guide": "reading_guide.md",
        "section_notes": "section_notes.md",
        "concepts": "concepts.md",
        "equations": "equations.md",
        "argument_map": "argument_map.md",
        "questions": "questions.md",
        "self_test": "self_test.md",
    }

    for artifact_type, filename in artifact_files.items():
        content = artifacts.get(artifact_type, "")
        if content:
            _write_artifact_file(
                paper_dir / filename,
                content,
                artifact_type,
                prompt_version,
            )

    logger.info(f"Vault written: {paper_dir}")
    return paper_dir


def _write_index(document: Document, paper_dir: Path, artifacts: dict[str, str]) -> None:
    """Write the index.md file for a paper.

    Parameters:
        document: Source document.
        paper_dir: Paper vault directory.
        artifacts: Available artifacts.
    """
    authors_str = ", ".join(document.authors) if document.authors else "Unknown"
    available_links = []
    link_map = {
        "summary": "summary",
        "reading_guide": "reading_guide",
        "section_notes": "section_notes",
        "concepts": "concepts",
        "equations": "equations",
        "argument_map": "argument_map",
        "questions": "questions",
        "self_test": "self_test",
    }

    for artifact_type, link_name in link_map.items():
        if artifacts.get(artifact_type):
            available_links.append(f"- [[{link_name}]]")

    links_section = "\n".join(available_links) if available_links else "- (no artifacts generated)"

    content = f"""# {document.title}

## Metadata

- Authors: {authors_str}
- Source: {document.source_path or document.source_url or "Unknown"}
- Imported: {document.imported_at.strftime("%Y-%m-%d %H:%M")}
- Status: {document.status}
- Document ID: {document.id}

## Reading Status

- [ ] First pass
- [ ] Section notes reviewed
- [ ] Equations reviewed
- [ ] Questions answered
- [ ] Self-test completed

## Main Files

{links_section}

## My Notes


## Open Questions


## Final Understanding

"""
    index_path = paper_dir / "index.md"

    # Do not overwrite existing index if it has user content
    if index_path.exists():
        existing = index_path.read_text(encoding="utf-8")
        if "## My Notes" in existing:
            # Preserve user content sections
            _merge_index(index_path, content, existing)
            return

    index_path.write_text(content, encoding="utf-8")


def _merge_index(index_path: Path, new_content: str, existing_content: str) -> None:
    """Merge new index metadata with existing user notes.

    Preserves everything after '## My Notes' from the existing file.

    Parameters:
        index_path: Path to the index file.
        new_content: Newly generated content.
        existing_content: Existing file content.
    """
    # Extract user sections from existing
    user_marker = "## My Notes"
    user_idx = existing_content.find(user_marker)
    if user_idx == -1:
        index_path.write_text(new_content, encoding="utf-8")
        return

    user_section = existing_content[user_idx:]

    # Take generated part from new content up to user marker
    new_idx = new_content.find(user_marker)
    if new_idx == -1:
        index_path.write_text(new_content, encoding="utf-8")
        return

    merged = new_content[:new_idx] + user_section
    index_path.write_text(merged, encoding="utf-8")


def _write_artifact_file(
    file_path: Path,
    content: str,
    artifact_type: str,
    prompt_version: str,
) -> None:
    """Write an artifact file with managed block markers.

    If the file exists and has user content outside managed blocks,
    only the managed block is replaced.

    Parameters:
        file_path: Destination file path.
        content: Generated markdown content.
        artifact_type: Type of artifact.
        prompt_version: Current prompt version.
    """
    start_marker = MANAGED_BLOCK_START.format(
        artifact_type=artifact_type, version=prompt_version
    )
    end_marker = MANAGED_BLOCK_END
    managed_content = f"{start_marker}\n{content}\n{end_marker}\n"

    if file_path.exists():
        existing = file_path.read_text(encoding="utf-8")

        # Check for existing managed block
        pattern = re.compile(
            r"<!-- rb:managed:start.*?-->.*?<!-- rb:managed:end -->",
            re.DOTALL,
        )
        if pattern.search(existing):
            # Replace only the managed block
            updated = pattern.sub(managed_content.strip(), existing)
            file_path.write_text(updated, encoding="utf-8")
            return

        # No managed block found but file exists — backup and write new
        _backup_file(file_path)

    file_path.write_text(managed_content, encoding="utf-8")


def _backup_file(file_path: Path) -> None:
    """Create a backup of an existing file in .history directory.

    Parameters:
        file_path: File to back up.
    """
    history_dir = file_path.parent.parent / ".history"
    history_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_name = f"{file_path.stem}_{timestamp}{file_path.suffix}"
    backup_path = history_dir / backup_name

    import shutil
    shutil.copy2(file_path, backup_path)
    logger.info(f"Backed up {file_path.name} to {backup_path}")
