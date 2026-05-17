"""Deterministic artifact validation for PaperThread.

Inspects generated markdown artifacts for structural completeness,
evidence locator presence, support mode labels, and claim discipline
before quality scoring decides publish/downgrade/suppress.
"""

import re
from dataclasses import dataclass, field

# Evidence locator patterns (English and Korean)
LOCATOR_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\[Section:\s*.+?\|\s*Page:\s*\d+\s*\|\s*Chunk:\s*.+?\]"),
    re.compile(r"\[섹션:\s*.+?\|\s*페이지:\s*\d+\s*\|\s*청크:\s*.+?\]"),
    re.compile(r"chunk_id=\S+"),
    re.compile(r"page=p?\.\d+"),
    re.compile(r"section=\S+"),
]

# Contract-valid support modes
VALID_SUPPORT_MODES: set[str] = {
    "theoretical", "empirical", "numerical", "simulation",
    "statistical", "scientific_inference", "hybrid", "unsupported",
}

# Deprecated support modes that must NOT appear
DEPRECATED_SUPPORT_MODES: set[str] = {
    "stated", "implied", "experimental", "formal_proof", "cited", "assumed",
}

# Interpretation labels
INTERPRETATION_LABELS: list[str] = [
    "Paper Fact", "Agent Inference", "Unresolved",
    "[Paper Fact]", "[Agent Inference]", "[Unresolved]",
]

# Claim-like statement patterns
CLAIM_LIKE_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"the paper (claims|shows|proposes|demonstrates)", re.IGNORECASE),
    re.compile(r"the authors (show|propose|demonstrate|prove)", re.IGNORECASE),
    re.compile(r"(본 논문|이 연구|저자)(은|는|에서|이|가)", re.IGNORECASE),
    re.compile(r"\[Paper Fact\]"),
    re.compile(r"\[paper_fact\]", re.IGNORECASE),
]

# Required sections per artifact type
REQUIRED_SECTIONS: dict[str, list[str]] = {
    "summary": [
        "TL;DR", "Problem", "Main Contribution", "Key Idea",
        "Method Overview", "Evidence", "Limitations",
    ],
    "reading_guide": [
        "Before Reading", "Required background", "Questions to keep in mind",
        "Reading Strategy", "Section-by-section",
    ],
    "section_notes": ["Section", "Role in the paper", "Main content"],
    "concepts": [
        "Core Concepts", "Intuitive explanation", "Technical definition",
        "Role in this paper",
    ],
    "equations": [
        "Equation", "Variables", "Intuition", "How it is used",
    ],
    "argument_map": [
        "Main Claim", "Supporting Claims", "Evidence",
        "Assumptions", "Logical Flow",
    ],
    "questions": ["Clarification", "Conceptual", "Critical"],
    "self_test": ["Level 1", "Level 2", "Level 3", "Level 4"],
}

# Grounded artifact types that require evidence locators
GROUNDED_ARTIFACT_TYPES: set[str] = {
    "summary", "section_notes", "concepts", "equations", "argument_map",
}


@dataclass
class ArtifactValidation:
    """Result of deterministic artifact validation.

    Attributes:
        artifact_type: Type of artifact validated.
        required_sections_present: Whether all required sections are present.
        missing_sections: List of missing required section names.
        has_paper_fact_label: Whether Paper Fact labels exist.
        has_agent_inference_label: Whether Agent Inference labels exist.
        has_unresolved_label: Whether Unresolved labels exist.
        has_support_mode: Whether any valid support mode label exists.
        has_evidence_locator: Whether any evidence locator exists.
        locator_count: Number of evidence locators found.
        claim_like_statement_count: Number of claim-like statements.
        unanchored_claim_count: Claims without nearby evidence locator.
        warnings: Non-blocking issues.
        errors: Blocking issues that prevent publish.
    """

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
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)


def validate_artifact(artifact_text: str, artifact_type: str) -> ArtifactValidation:
    """Validate a generated artifact for structural completeness and evidence discipline.

    Parameters:
        artifact_text: The generated markdown content.
        artifact_type: Type of artifact.

    Returns:
        ArtifactValidation with all check results.
    """
    missing = _check_required_sections(artifact_text, artifact_type)
    locator_count = _count_locators(artifact_text)
    has_support = _has_valid_support_mode(artifact_text)
    deprecated = _find_deprecated_modes(artifact_text)
    claim_count = _count_claim_like_statements(artifact_text)
    unanchored = _count_unanchored_claims(artifact_text)

    has_pf = any(lbl in artifact_text for lbl in ("Paper Fact", "[Paper Fact]"))
    has_ai = any(lbl in artifact_text for lbl in ("Agent Inference", "[Agent Inference]"))
    has_ur = any(lbl in artifact_text for lbl in ("Unresolved", "[Unresolved]"))

    warnings: list[str] = []
    errors: list[str] = []

    is_grounded = artifact_type in GROUNDED_ARTIFACT_TYPES

    # Error: deprecated support modes found
    for mode in deprecated:
        errors.append(f"Deprecated support mode '{mode}' detected")

    if is_grounded:
        # Error: no evidence locator in grounded artifact
        if locator_count == 0:
            errors.append("No evidence locator found in grounded artifact")

        # Error: no support mode in grounded artifact with claims
        if claim_count > 0 and not has_support:
            errors.append("Claims present but no valid support mode label found")

        # Warning: no interpretation labels
        if not (has_pf or has_ai or has_ur):
            warnings.append(
                "No Paper Fact / Agent Inference / Unresolved labels found"
            )

        # Warning: unanchored claims
        if unanchored > 0:
            warnings.append(
                f"{unanchored} claim-like statement(s) without nearby locator"
            )
    else:
        # Non-grounded: warn if completely generic
        if locator_count == 0 and claim_count == 0:
            warnings.append("No paper-specific references found (may be generic)")

    # Missing sections
    if missing:
        if is_grounded:
            errors.append(f"Missing required sections: {', '.join(missing)}")
        else:
            warnings.append(f"Missing sections: {', '.join(missing)}")

    return ArtifactValidation(
        artifact_type=artifact_type,
        required_sections_present=len(missing) == 0,
        missing_sections=missing,
        has_paper_fact_label=has_pf,
        has_agent_inference_label=has_ai,
        has_unresolved_label=has_ur,
        has_support_mode=has_support,
        has_evidence_locator=locator_count > 0,
        locator_count=locator_count,
        claim_like_statement_count=claim_count,
        unanchored_claim_count=unanchored,
        warnings=warnings,
        errors=errors,
    )


def _check_required_sections(text: str, artifact_type: str) -> list[str]:
    """Check which required sections are missing.

    Parameters:
        text: Artifact markdown content.
        artifact_type: Artifact type.

    Returns:
        List of missing section names.
    """
    required = REQUIRED_SECTIONS.get(artifact_type, [])
    text_lower = text.lower()
    return [s for s in required if s.lower() not in text_lower]


def _count_locators(text: str) -> int:
    """Count evidence locator occurrences in text.

    Parameters:
        text: Artifact markdown content.

    Returns:
        Total locator count.
    """
    count = 0
    for pattern in LOCATOR_PATTERNS:
        count += len(pattern.findall(text))
    return count


def _has_valid_support_mode(text: str) -> bool:
    """Check if any valid support mode label appears in text.

    Parameters:
        text: Artifact markdown content.

    Returns:
        True if at least one valid support mode is found.
    """
    text_lower = text.lower()
    return any(mode in text_lower for mode in VALID_SUPPORT_MODES)


def _find_deprecated_modes(text: str) -> list[str]:
    """Find any deprecated support mode labels in text.

    Parameters:
        text: Artifact markdown content.

    Returns:
        List of deprecated modes found.
    """
    found: list[str] = []
    text_lower = text.lower()
    for mode in DEPRECATED_SUPPORT_MODES:
        # Match as standalone word to avoid false positives
        pattern = re.compile(rf"\b{mode}\b")
        if pattern.search(text_lower):
            found.append(mode)
    return found


def _count_claim_like_statements(text: str) -> int:
    """Count claim-like statements in text.

    Parameters:
        text: Artifact markdown content.

    Returns:
        Number of claim-like lines.
    """
    count = 0
    for pattern in CLAIM_LIKE_PATTERNS:
        count += len(pattern.findall(text))
    return count


def _count_unanchored_claims(text: str) -> int:
    """Count claim-like statements that lack a nearby evidence locator.

    A claim is considered anchored if an evidence locator appears within
    5 lines before or after the claim line.

    Parameters:
        text: Artifact markdown content.

    Returns:
        Number of unanchored claim-like statements.
    """
    lines = text.split("\n")
    locator_lines: set[int] = set()
    claim_lines: list[int] = []

    for i, line in enumerate(lines):
        for pattern in LOCATOR_PATTERNS:
            if pattern.search(line):
                locator_lines.add(i)
                break

        for pattern in CLAIM_LIKE_PATTERNS:
            if pattern.search(line):
                claim_lines.append(i)
                break

    anchor_window = 5
    unanchored = 0
    for claim_line in claim_lines:
        anchored = any(
            abs(claim_line - loc_line) <= anchor_window
            for loc_line in locator_lines
        )
        if not anchored:
            unanchored += 1

    return unanchored
