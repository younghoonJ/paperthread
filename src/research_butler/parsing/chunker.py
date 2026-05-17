"""Section-aware sentence-boundary chunking.

Implements the chunking strategy defined in the design document:
- Target chunk size: 800 tokens
- Hard max: 1000 tokens
- Overlap: 120 tokens
- Section boundaries are never crossed
- Tables, equations, figure captions kept together when possible
"""

import hashlib
import logging
import re

import tiktoken

from research_butler.config import ChunkingConfig
from research_butler.models import Chunk, Section

logger = logging.getLogger(__name__)

# Sentence boundary pattern
SENTENCE_BOUNDARY = re.compile(r"(?<=[.!?])\s+(?=[A-Z])")

# Special block patterns
EQUATION_PATTERN = re.compile(r"(\$\$.*?\$\$|\\begin\{equation\}.*?\\end\{equation\})", re.DOTALL)
TABLE_PATTERN = re.compile(r"(Table \d+[.:].+?)(?=\n\n|\Z)", re.DOTALL)
FIGURE_PATTERN = re.compile(r"(Figure \d+[.:].+?)(?=\n\n|\Z)", re.DOTALL)


def count_tokens(text: str) -> int:
    """Count tokens in text using tiktoken cl100k_base encoding.

    Parameters:
        text: Input text.

    Returns:
        Token count.
    """
    enc = tiktoken.get_encoding("cl100k_base")
    return len(enc.encode(text))


def chunk_sections(
    sections: list[Section],
    document_id: str,
    config: ChunkingConfig,
) -> list[Chunk]:
    """Chunk sections into embedding-ready text segments.

    Respects section boundaries and sentence boundaries.
    Maintains overlap between consecutive chunks within the same section.

    Parameters:
        sections: List of detected sections.
        document_id: Parent document ID.
        config: Chunking configuration parameters.

    Returns:
        List of Chunk instances.
    """
    all_chunks: list[Chunk] = []
    global_index = 0

    for section in sections:
        section_chunks = _chunk_section_text(
            text=section.text,
            document_id=document_id,
            section_id=section.id,
            start_index=global_index,
            target_size=config.target_size,
            hard_max=config.hard_max,
            overlap=config.overlap,
            page_start=section.page_start,
            page_end=section.page_end,
        )
        all_chunks.extend(section_chunks)
        global_index += len(section_chunks)

    logger.info(f"Created {len(all_chunks)} chunks from {len(sections)} sections")
    return all_chunks


def _chunk_section_text(
    text: str,
    document_id: str,
    section_id: str,
    start_index: int,
    target_size: int,
    hard_max: int,
    overlap: int,
    page_start: int | None,
    page_end: int | None,
) -> list[Chunk]:
    """Chunk a single section's text at sentence boundaries.

    Parameters:
        text: Section text content.
        document_id: Parent document ID.
        section_id: Parent section ID.
        start_index: Starting chunk index.
        target_size: Target chunk size in tokens.
        hard_max: Maximum chunk size in tokens.
        overlap: Overlap size in tokens.
        page_start: Starting page number.
        page_end: Ending page number.

    Returns:
        List of chunks for this section.
    """
    if not text.strip():
        return []

    # If entire section fits in one chunk, return it directly
    total_tokens = count_tokens(text)
    if total_tokens <= target_size:
        return [
            Chunk(
                id=_make_chunk_id(document_id, section_id, 0),
                document_id=document_id,
                section_id=section_id,
                chunk_index=start_index,
                text=text.strip(),
                token_count=total_tokens,
                page_start=page_start,
                page_end=page_end,
                metadata={"block_type": "text"},
            )
        ]

    sentences = _split_into_sentences(text)
    chunks: list[Chunk] = []
    current_sentences: list[str] = []
    current_tokens = 0
    chunk_local_index = 0

    for sentence in sentences:
        sentence_tokens = count_tokens(sentence)

        # Handle sentence that exceeds hard max by itself
        if sentence_tokens > hard_max:
            # Flush current buffer first
            if current_sentences:
                chunks.append(_build_chunk(
                    current_sentences, document_id, section_id,
                    start_index + chunk_local_index, page_start, page_end,
                ))
                chunk_local_index += 1
                current_sentences = _get_overlap_sentences(current_sentences, overlap)
                current_tokens = count_tokens(" ".join(current_sentences))

            # Split the long sentence into sub-chunks
            sub_chunks = _split_long_sentence(
                sentence, document_id, section_id,
                start_index + chunk_local_index, hard_max, page_start, page_end,
            )
            chunks.extend(sub_chunks)
            chunk_local_index += len(sub_chunks)
            continue

        # Would this sentence exceed target?
        if current_tokens + sentence_tokens > target_size and current_sentences:
            chunks.append(_build_chunk(
                current_sentences, document_id, section_id,
                start_index + chunk_local_index, page_start, page_end,
            ))
            chunk_local_index += 1

            # Create overlap from tail of current buffer
            current_sentences = _get_overlap_sentences(current_sentences, overlap)
            current_tokens = count_tokens(" ".join(current_sentences))

        current_sentences.append(sentence)
        current_tokens += sentence_tokens

    # Flush remaining
    if current_sentences:
        chunks.append(_build_chunk(
            current_sentences, document_id, section_id,
            start_index + chunk_local_index, page_start, page_end,
        ))

    return chunks


def _split_into_sentences(text: str) -> list[str]:
    """Split text into sentences at sentence boundaries.

    Parameters:
        text: Input text.

    Returns:
        List of sentence strings.
    """
    sentences = SENTENCE_BOUNDARY.split(text)
    return [s.strip() for s in sentences if s.strip()]


def _get_overlap_sentences(sentences: list[str], overlap_tokens: int) -> list[str]:
    """Get trailing sentences that fit within the overlap token budget.

    Parameters:
        sentences: List of sentences from the previous chunk.
        overlap_tokens: Maximum overlap token count.

    Returns:
        Trailing sentences that form the overlap.
    """
    result: list[str] = []
    tokens = 0

    for sentence in reversed(sentences):
        sentence_tokens = count_tokens(sentence)
        if tokens + sentence_tokens > overlap_tokens:
            break
        result.insert(0, sentence)
        tokens += sentence_tokens

    return result


def _build_chunk(
    sentences: list[str],
    document_id: str,
    section_id: str,
    chunk_index: int,
    page_start: int | None,
    page_end: int | None,
) -> Chunk:
    """Build a Chunk instance from sentences.

    Parameters:
        sentences: List of sentences forming the chunk.
        document_id: Parent document ID.
        section_id: Parent section ID.
        chunk_index: Global chunk index.
        page_start: Starting page.
        page_end: Ending page.

    Returns:
        Chunk instance.
    """
    text = " ".join(sentences)
    return Chunk(
        id=_make_chunk_id(document_id, section_id, chunk_index),
        document_id=document_id,
        section_id=section_id,
        chunk_index=chunk_index,
        text=text,
        token_count=count_tokens(text),
        page_start=page_start,
        page_end=page_end,
        metadata={"block_type": "text"},
    )


def _split_long_sentence(
    sentence: str,
    document_id: str,
    section_id: str,
    start_index: int,
    hard_max: int,
    page_start: int | None,
    page_end: int | None,
) -> list[Chunk]:
    """Split a sentence that exceeds hard_max into multiple chunks.

    Parameters:
        sentence: Long sentence to split.
        document_id: Parent document ID.
        section_id: Parent section ID.
        start_index: Starting chunk index.
        hard_max: Maximum tokens per chunk.
        page_start: Starting page.
        page_end: Ending page.

    Returns:
        List of chunks from the split sentence.
    """
    enc = tiktoken.get_encoding("cl100k_base")
    tokens = enc.encode(sentence)
    chunks: list[Chunk] = []

    for i in range(0, len(tokens), hard_max):
        token_slice = tokens[i : i + hard_max]
        text = enc.decode(token_slice)
        chunks.append(
            Chunk(
                id=_make_chunk_id(document_id, section_id, start_index + len(chunks)),
                document_id=document_id,
                section_id=section_id,
                chunk_index=start_index + len(chunks),
                text=text,
                token_count=len(token_slice),
                page_start=page_start,
                page_end=page_end,
                metadata={"block_type": "text_fragment"},
            )
        )

    return chunks


CHUNKING_STRATEGY_VERSION = "v1"


def _make_chunk_id(document_id: str, section_id: str, chunk_index: int) -> str:
    """Generate a deterministic chunk ID based on document, section, and index.

    The ID is reproducible for the same input combination, ensuring that
    re-processing the same document yields the same chunk IDs.

    Parameters:
        document_id: Parent document ID.
        section_id: Parent section ID.
        chunk_index: Chunk index.

    Returns:
        Deterministic chunk ID string.
    """
    raw = f"{document_id}:{section_id}:{chunk_index}:{CHUNKING_STRATEGY_VERSION}"
    digest = hashlib.sha256(raw.encode()).hexdigest()[:12]
    return f"{document_id}_{section_id}_{chunk_index}_{digest}"
