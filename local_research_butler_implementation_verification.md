# Local Research Butler Implementation Verification

Author: Codex (OpenAI)  
Date: 2026-05-17  
Audience: Younghoon and Claude implementation agent  
Purpose: Record implementation verification results against `local_research_butler_deep_reading_design.md` and `local_research_butler_paper_reading_contract.md`.

---

# 1. Verification Summary

The current implementation is a working Python package skeleton for ingesting, parsing, chunking, indexing, and generating basic Claude CLI artifacts.

It is not yet acceptable as a complete MVP paper-reading implementation under the supplemental paper-reading contract.

The main gap is that generated artifacts are produced directly from raw paper text and section summaries, without the required intermediate claim/evidence model:

```text
paper text
-> extracted claim
-> support mode
-> evidence location
-> interpretation status
-> generated artifact section
```

# 2. Commands Run

```text
.venv/bin/python -m pytest
```

Result:

```text
27 passed in 0.92s
```

```text
.venv/bin/python -m compileall src tests
```

Result:

```text
passed
```

```text
.venv/bin/ruff check src tests
```

Result:

```text
failed: 11 errors
```

Additional environment checks:

```text
python -m pytest
```

Result:

```text
blocked: python command not found
```

```text
python3 -m pytest
```

Result:

```text
blocked: system python3 has no pytest installed
```

# 3. Findings

## 3.1 High: Claim-Grounded Reading Pipeline Is Missing

Contract requirement:

- Extract candidate claims.
- Attach evidence locators.
- Classify support mode per claim.
- Separate paper facts, agent inferences, and unresolved points.
- Generate artifacts from this grounded representation.

Current implementation:

- `run_deep_reading_workflow()` parses the PDF, detects sections, chunks text, indexes chunks, then sends `parsed_text` and `sections_text` directly to each agent.
- No normalized `PaperClaim` model exists.
- No `EvidenceLocator` model exists.
- No support-mode classification exists.
- No artifact-level evidence coverage check is enforced.

Relevant files:

- `src/research_butler/reading/workflow.py`
- `src/research_butler/agents/base.py`
- `src/research_butler/agents/summary_agent.py`

Impact:

The system can produce plausible summaries, but it cannot guarantee that core conclusions are traceable to source locations.

Required fix:

Add an intermediate claim/evidence extraction layer before artifact generation.

## 3.2 High: Required Artifacts Are Incomplete

Contract-required artifact set includes:

```text
summary.md
reading_guide.md
section_notes.md
concepts.md
equations.md
argument_map.md
questions.md
self_test.md
```

Current implementation generates and writes only:

```text
summary.md
reading_guide.md
section_notes.md
questions.md
self_test.md
```

Relevant files:

- `src/research_butler/reading/workflow.py`
- `src/research_butler/templates/vault_writer.py`

Impact:

The implementation misses the contract depth for concept extraction, equation/formal-object understanding, and argument dependency reconstruction.

Required fix:

Implement and wire agents or deterministic extractors for:

- `concepts`
- `equations`
- `argument_map`

Then add them to workflow sequencing, vault writing, metadata recording, and tests.

## 3.3 High: Evidence Locators Cannot Be Reliably Produced

Contract requirement:

```yaml
evidence_locator:
  document_id: string
  section_id: string | null
  section_title: string | null
  page_start: int | null
  page_end: int | null
  chunk_id: string
  quote_digest: string
  block_type: paragraph | equation | table | figure_caption | reference | unknown
```

Current implementation:

- `extract_pdf_text()` concatenates page text without stable page markers.
- `detect_sections()` does not preserve page ranges.
- chunks inherit `page_start` and `page_end`, but sections usually have these fields as `None`.
- chunk IDs include a random `uuid4()` suffix even though the docstring says deterministic.

Relevant files:

- `src/research_butler/ingestion/pdf_loader.py`
- `src/research_butler/parsing/section_detector.py`
- `src/research_butler/parsing/chunker.py`

Impact:

Artifacts cannot reliably cite page/section/chunk evidence. Regeneration may also produce different chunk IDs for the same document content.

Required fix:

Preserve page spans during text extraction and propagate them into sections and chunks. Use deterministic chunk IDs based on document ID, section ID, chunk index, and a source-span digest.

## 3.4 Medium: Quality Gate Exists But Is Not Enforced

Current implementation includes `evaluate_artifact()`, but workflow does not call it before writing or accepting artifacts.

Relevant files:

- `src/research_butler/evals/quality_scorer.py`
- `src/research_butler/reading/workflow.py`

Impact:

The configured policy:

```text
publish
low_confidence
suppressed_low_quality
```

is not applied to generated artifacts.

Required fix:

Call the quality evaluator after each agent output and before vault writing. Store quality status in metadata and suppress or mark low-confidence artifacts according to configured thresholds.

## 3.5 Medium: Claude CLI Prompts Do Not Include Required Contract Fields

Contract requirement:

Each Claude prompt must include:

- current artifact type
- allowed source chunks
- evidence locator format
- Paper Facts vs Agent Inferences rule
- support mode labels
- instruction not to invent missing section, figure, table, or equation references
- exact markdown output schema

Current implementation:

- prompts include general grounding instructions
- prompts pass full text truncated to `document_text[:30000]`
- prompts do not pass structured allowed chunks
- prompts do not require evidence locator rows
- prompts do not require support-mode labels

Relevant files:

- `src/research_butler/agents/base.py`
- `src/research_butler/agents/summary_agent.py`
- `src/research_butler/agents/reading_guide_agent.py`
- `src/research_butler/agents/section_explainer_agent.py`
- `src/research_butler/agents/question_agent.py`
- `src/research_butler/agents/self_test_agent.py`

Impact:

Claude can generate useful prose, but the prompt contract is too weak for auditable deep paper reading.

Required fix:

Switch prompts from raw full-text snippets to structured source packets containing chunk IDs, section titles, page spans, block types, and source excerpts.

## 3.6 Low: Application Lint Fails

`ruff check src tests` reports 11 issues.

Examples:

- unused import: `Path` in `src/research_butler/agents/base.py`
- unused variable: `settings` in `src/research_butler/app/cli.py`
- unused import: `Chunk` in `src/research_butler/reading/workflow.py`
- unused import: `json` in `src/research_butler/storage/vector_store.py`
- line length violations in `cli.py`, `workflow.py`, and `metadata_db.py`
- import ordering issues in `config.py`, `tests/test_config.py`, and `tests/test_metadata_db.py`

Required fix:

Run formatting/lint fixes and keep `ruff check src tests` clean.

# 4. Test Coverage Assessment

Current tests cover:

- configuration loading
- metadata DB document/section/chunk basics
- section detection basics
- chunking basics

Current tests do not cover:

- Claude CLI health check and failure handling
- `call_claude()` timeout, nonzero exit, and empty output paths
- full workflow success and partial-agent-failure behavior
- vault writer managed-block replacement and user note preservation
- vector store indexing/query/delete behavior
- quality scoring decisions
- paper-reading contract artifacts
- evidence locator propagation
- concepts/equations/argument-map generation

# 5. Recommended Next Implementation Order

1. Preserve page spans and deterministic source locators during PDF extraction.
2. Add `EvidenceLocator` and `PaperClaim` models.
3. Implement claim extraction and support-mode classification before agent artifact generation.
4. Change Claude prompts to consume structured source chunks instead of raw truncated document text.
5. Add `concepts`, `equations`, and `argument_map` artifact generation.
6. Enforce quality scoring before vault writing.
7. Add workflow, agent, vault writer, quality scorer, and vector store tests.
8. Fix lint so `ruff check src tests` passes.

# 6. Current Acceptance Decision

Status:

```text
not accepted as complete MVP
```

Reason:

The implementation passes its current unit tests, but the tests cover only foundational parsing/storage pieces. The core deep-reading contract is not yet implemented in the workflow.

Acceptable partial label:

```text
foundation implemented; paper-reading contract pending
```
