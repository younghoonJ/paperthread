"""Source packet builder for structured agent prompts.

Transforms raw text, sections, chunks, and claims into structured
source packets that agents consume. Each packet includes chunk IDs,
section titles, page spans, block types, and source excerpts so that
agent outputs can be traced back to source material.
"""

from research_butler.models import Chunk, PaperClaim, Section
from research_butler.reading.claim_extractor import format_claims_for_prompt


def build_source_packet(
    sections: list[Section],
    chunks: list[Chunk],
    claims: list[PaperClaim],
    max_chars: int = 25000,
) -> str:
    """Build a structured source packet for agent prompts.

    The source packet includes:
    - Section structure with page ranges
    - Chunk-level source excerpts with IDs and metadata
    - Extracted claims with evidence locators

    Parameters:
        sections: Document sections.
        chunks: Document chunks.
        claims: Extracted paper claims.
        max_chars: Maximum character budget for the packet.

    Returns:
        Formatted source packet string.
    """
    parts: list[str] = []

    # Part 1: Section structure
    parts.append("## Document Structure\n")
    for section in sections:
        page_info = ""
        if section.page_start is not None:
            page_info = f" (p.{section.page_start}"
            if section.page_end is not None and section.page_end != section.page_start:
                page_info += f"–{section.page_end}"
            page_info += ")"
        indent = "  " * (section.level - 1)
        parts.append(f"{indent}- {section.title}{page_info}")
    parts.append("")

    # Part 2: Claims
    claims_text = format_claims_for_prompt(claims)
    parts.append(claims_text)
    parts.append("")

    # Part 3: Source chunks (up to budget)
    parts.append("## Source Chunks\n")
    char_budget = max_chars - len("\n".join(parts))
    used = 0

    for chunk in chunks:
        chunk_block = _format_chunk(chunk)
        if used + len(chunk_block) > char_budget:
            parts.append(f"(... {len(chunks) - chunks.index(chunk)} more chunks omitted ...)")
            break
        parts.append(chunk_block)
        used += len(chunk_block)

    return "\n".join(parts)


def build_sections_summary(sections: list[Section], claims: list[PaperClaim]) -> str:
    """Build a concise section summary with claim counts.

    Parameters:
        sections: Document sections.
        claims: Extracted paper claims.

    Returns:
        Formatted section summary.
    """
    # Count claims per section
    claims_by_section: dict[str, int] = {}
    for claim in claims:
        sid = claim.evidence_locator.section_id or "unknown"
        claims_by_section[sid] = claims_by_section.get(sid, 0) + 1

    lines: list[str] = []
    for section in sections:
        page_info = ""
        if section.page_start is not None:
            page_info = f" [p.{section.page_start}–{section.page_end or section.page_start}]"

        claim_count = claims_by_section.get(section.id, 0)
        claim_info = f" ({claim_count} claims)" if claim_count else ""

        indent = "  " * (section.level - 1)
        preview = section.text[:80].replace("\n", " ")
        lines.append(f"{indent}{section.order + 1}. [{section.title}]{page_info}{claim_info}")
        lines.append(f"{indent}   {preview}...")

    return "\n".join(lines)


def _format_chunk(chunk: Chunk) -> str:
    """Format a single chunk as a source block for prompts.

    Parameters:
        chunk: Chunk instance.

    Returns:
        Formatted chunk string with metadata header.
    """
    page_info = ""
    if chunk.page_start is not None:
        page_info = f"p.{chunk.page_start}"
        if chunk.page_end is not None and chunk.page_end != chunk.page_start:
            page_info += f"–{chunk.page_end}"

    block_type = chunk.metadata.get("block_type", "text")

    header = (
        f"[chunk_id={chunk.id} | section={chunk.section_id or 'none'} | "
        f"page={page_info or 'unknown'} | type={block_type}]"
    )
    return f"{header}\n{chunk.text}\n"
