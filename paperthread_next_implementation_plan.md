# PaperThread Next Implementation Plan

Author: Codex (OpenAI)  
Date: 2026-05-17  
Audience: Claude implementation agent  
Purpose: Define the next implementation steps after the first successful end-to-end smoke run.

---

# 1. Current State

The current implementation can run an end-to-end ingest on a synthetic PDF:

```text
PDF -> text extraction -> section detection -> chunking -> Chroma indexing
-> claim extraction -> Claude artifact generation -> quality scoring -> vault output
```

Verified smoke result:

```text
Document status: written
Claims extracted: 3
Artifacts: 0 published, 5 low-confidence, 3 suppressed, 0 failed
```

This confirms that the pipeline works, but quality scoring is still too heuristic-heavy. The next implementation should focus on making artifact acceptance more deterministic and easier to calibrate.

---

# 2. Implementation Priority

Recommended order:

```text
P0. Rename project to PaperThread
P1. Add ArtifactValidator
P2. Calibrate quality scorer using validator results
P3. Add real-paper smoke script
P4. Tighten Claude artifact output schemas
```

If time is limited, implement P1 and P2 first. If preparing a public push, implement P0 first.

---

# 3. P0: Rename Project to PaperThread

## Goal

Rename user-facing project identity from `research-butler` to `paperthread`.

## Required Changes

Update:

```text
pyproject.toml
src/research_butler/
tests imports
CLI script name
README or project docs if present
config comments where applicable
generated package metadata
```

Target naming:

```text
Repo: paperthread
Display name: PaperThread
Package: paperthread
CLI: paperthread
Description: Local, evidence-grounded paper reading assistant.
```

## Compatibility Option

During transition, an alias may be kept:

```text
research-butler -> paperthread
```

But the preferred final state is a single canonical package and CLI name.

## Acceptance Criteria

```text
.venv/bin/python -m pytest
.venv/bin/ruff check src tests
.venv/bin/python -m compileall src tests
.venv/bin/python -m paperthread.app.cli --help
```

All commands must pass.

---

# 4. P1: ArtifactValidator

## Goal

Add deterministic validation for generated markdown artifacts before quality scoring decides whether to publish, downgrade, or suppress.

The validator should inspect artifact structure and evidence discipline directly instead of relying only on semantic similarity and claim regexes.

## New Module

Create:

```text
src/paperthread/evals/artifact_validator.py
```

If P0 rename is deferred, use:

```text
src/research_butler/evals/artifact_validator.py
```

## Core Dataclass

```python
@dataclass
class ArtifactValidation:
    artifact_type: str
    required_sections_present: bool
    missing_sections: list[str]
    has_paper_fact_label: bool
    has_agent_inference_label: bool
    has_unresolved_label: bool
    has_support_mode: bool
    has_evidence_locator: bool
    locator_count: int
    claim_like_statement_count: int
    unanchored_claim_count: int
    warnings: list[str]
    errors: list[str]
```

## Required Checks

For grounded artifact types:

```text
summary
section_notes
concepts
equations
argument_map
```

The validator MUST check:

```text
- required artifact sections are present
- at least one evidence locator exists
- support mode label exists when a claim is made
- Paper Fact / Agent Inference / Unresolved labels are used or equivalent sections exist
- claim-like lines without nearby locator are counted as unanchored
```

For non-grounded or guidance artifact types:

```text
reading_guide
questions
self_test
```

The validator SHOULD check:

```text
- required sections are present
- paper-specific references exist
- generic-only output is warned
```

## Evidence Locator Pattern

Support at least:

```text
[Section: <title> | Page: <N> | Chunk: <chunk_id>]
[섹션: <title> | 페이지: <N> | 청크: <chunk_id>]
```

Also accept source packet style references if artifact output uses them:

```text
chunk_id=<chunk_id>
page=<N>
section=<section_id>
```

## Support Mode Pattern

Recognize only contract modes:

```text
theoretical
empirical
numerical
simulation
statistical
scientific_inference
hybrid
unsupported
```

Do not accept deprecated modes:

```text
stated
implied
experimental
formal_proof
cited
assumed
```

If deprecated modes appear, add an error.

## Tests

Add:

```text
tests/test_artifact_validator.py
```

Minimum tests:

```text
test_summary_with_claim_evidence_map_passes
test_summary_missing_locator_fails_grounded_check
test_deprecated_support_mode_is_error
test_korean_locator_is_detected
test_reading_guide_without_locator_can_pass_with_warning
test_argument_map_requires_support_mode
```

---

# 5. P2: Quality Scorer Calibration

## Goal

Use `ArtifactValidation` as the first input to quality scoring.

Current quality scoring can over-penalize useful artifacts or under-penalize structurally grounded but unsupported text. The calibrated scorer should prioritize deterministic structure and locator checks before semantic similarity.

## Required Scoring Order

Use this order:

```text
1. malformed / empty check
2. required section coverage
3. ArtifactValidator result
4. evidence locator count and unanchored claim count
5. source chunk existence for referenced chunks
6. lexical overlap
7. vector similarity
```

## Decision Rules

For grounded artifact types:

```text
if no evidence locator:
    publish_decision = "low_confidence" or "suppressed"

if deprecated support mode appears:
    publish_decision = "suppressed"

if unanchored_claim_count > 0:
    publish_decision cannot be "publish"

if required sections are missing:
    publish_decision cannot be "publish"
```

Suggested thresholds:

```text
publish:
  required sections present
  locator_count >= 1
  unanchored_claim_count == 0
  no validator errors
  overall_score >= publish_threshold

low_confidence:
  structurally usable but missing some evidence or has warnings

suppressed:
  malformed, deprecated support modes, empty artifact, or severe grounding failure
```

## Required Tests

Update:

```text
tests/test_quality_scorer.py
```

Add tests:

```text
test_grounded_artifact_without_locator_cannot_publish
test_deprecated_support_mode_suppresses
test_validator_warning_downgrades_to_low_confidence
test_valid_locator_grounded_artifact_can_publish
test_questions_artifact_does_not_require_locator
```

---

# 6. P3: Real-Paper Smoke Script

## Goal

Add a manual smoke script for real PDFs without turning it into a unit test.

This script should make it easy to run:

```text
paperthread ingest path/to/paper.pdf
paperthread status --doc-id <id>
paperthread query "What is the main contribution?" --doc-id <id>
```

## New Script

Create:

```text
scripts/smoke_ingest.py
```

Behavior:

```text
- accepts a PDF path
- verifies file exists and suffix is .pdf
- runs ingest through the CLI or internal workflow
- prints document ID, vault path, claim count, artifact statuses
- runs one query smoke test
- exits nonzero if ingest fails
```

## Do Not

Do not add a large PDF fixture to the repository.

If sample PDFs are needed, document how to provide one locally:

```text
mkdir -p inbox/papers
cp ~/Downloads/some-paper.pdf inbox/papers/
scripts/smoke_ingest.py inbox/papers/some-paper.pdf
```

---

# 7. P4: Tighten Claude Output Schemas

## Goal

Make Claude outputs easier to validate deterministically.

Each grounded artifact prompt should require a small machine-checkable table.

## Required Table for Grounded Artifacts

Each of these artifacts:

```text
summary
section_notes
concepts
equations
argument_map
```

MUST include:

```markdown
## Claim-Evidence Map

| Claim | Support Mode | Evidence Locator | Status |
|---|---|---|---|
```

Allowed `Status` values:

```text
Paper Fact
Agent Inference
Unresolved
```

If an artifact has no applicable claims, it must include:

```markdown
## Claim-Evidence Map

No grounded claims were available from the provided source chunks.
```

But grounded artifacts with no claims must be at most `low_confidence`.

## Agent-Specific Requirements

### summary

Must include:

```text
Paper Metadata
Executive Summary
Main Claim
Claim-Evidence Map
Method / Mechanism
Evidence Scope
Limitations
Unresolved or Weakly Supported Points
```

### concepts

Each concept must include:

```text
Definition
Intuition
Role in this paper
Evidence Locator
Confidence
```

### equations

Each formal object must include:

```text
Original / Parsed Form
Variables
Intuition
Role in Argument
Proof or Derivation Status
Evidence Locator
```

If no equations are recoverable, output that explicitly.

### argument_map

Must include:

```text
Central Thesis
Dependency Chain
Claim Support Table
Assumptions
Weak Links
Evidence Mode Audit
Logical Consistency Check
```

---

# 8. Acceptance Gate

The implementation is acceptable when:

```text
.venv/bin/python -m pytest
.venv/bin/ruff check src tests
.venv/bin/python -m compileall src tests
```

all pass, and targeted checks show:

```text
- Korean no-claim summary is not publish
- deprecated support modes are rejected
- grounded artifact with missing evidence locator cannot publish
- grounded artifact with valid Claim-Evidence Map can publish
- reading guide can publish without evidence locator when structurally valid
```

Run one manual smoke:

```text
scripts/smoke_ingest.py /path/to/small-paper.pdf
```

Expected smoke result:

```text
- ingest succeeds
- document status becomes written
- vault index contains all generated artifact links
- query returns at least one source chunk
- no artifact generation fails
```

It is acceptable for some artifacts to be `low_confidence` or `suppressed` on a tiny synthetic PDF, but a normal real paper should produce at least one `publish` artifact after quality calibration.

---

# 9. Non-Goals

Do not implement these in this phase:

```text
- full theorem prover
- full citation graph analysis
- cloud consent workflow
- cross-paper synthesis
- GUI
- automatic downloading of papers from the internet
```

---

# 10. Final Implementation Note

This phase should make artifact acceptance deterministic enough that the system can distinguish:

```text
good grounded artifact
usable but weak artifact
structurally invalid or ungrounded artifact
```

The goal is not perfect semantic truth checking. The goal is to make every accepted artifact visibly traceable from claim to support mode to evidence locator.
