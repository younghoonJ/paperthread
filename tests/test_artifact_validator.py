"""Tests for deterministic artifact validation."""

from paperthread.evals.artifact_validator import validate_artifact


class TestGroundedArtifactValidation:
    """Tests for grounded artifact types (summary, section_notes, etc.)."""

    def test_summary_with_claim_evidence_map_passes(self) -> None:
        """Summary with locators, support mode, and labels passes validation."""
        text = """# Summary

## TL;DR
[Paper Fact] The paper proposes a new method.

## Problem
Existing methods are slow. [Section: Introduction | Page: 1 | Chunk: c001]

## Main Contribution
A faster algorithm. Support mode: empirical

## Key Idea
Use caching.

## Method Overview
Three steps. [Section: Method | Page: 3 | Chunk: c005]

## Evidence
Table 1 shows 30% improvement. Support mode: numerical

## Limitations
Only tested on small datasets. [Agent Inference]
"""
        result = validate_artifact(text, "summary")

        assert result.required_sections_present
        assert result.has_evidence_locator
        assert result.has_support_mode
        assert result.has_paper_fact_label
        assert result.locator_count >= 2
        assert len(result.errors) == 0

    def test_summary_missing_locator_fails_grounded_check(self) -> None:
        """Summary without any evidence locator produces an error."""
        text = """# Summary

## TL;DR
The paper proposes a method.

## Problem
Existing methods are slow.

## Main Contribution
A faster algorithm.

## Key Idea
Caching.

## Method Overview
Steps.

## Evidence
Results.

## Limitations
Limited.
"""
        result = validate_artifact(text, "summary")

        assert not result.has_evidence_locator
        assert any("No evidence locator" in e for e in result.errors)

    def test_deprecated_support_mode_is_error(self) -> None:
        """Deprecated support modes produce errors."""
        text = """# Argument Map

## Main Claim
The method works. Support mode: formal_proof

## Supporting Claims
Claim 1. Support mode: experimental

## Evidence
Results.

## Assumptions
Standard.

## Logical Flow
A -> B.

[Section: Method | Page: 2 | Chunk: c003]
"""
        result = validate_artifact(text, "argument_map")

        assert len(result.errors) >= 1
        deprecated_errors = [
            e for e in result.errors if "Deprecated" in e
        ]
        assert len(deprecated_errors) >= 1

    def test_korean_locator_is_detected(self) -> None:
        """Korean evidence locator format is recognized."""
        text = """# Summary

## TL;DR
새로운 방법을 제안합니다.

## Problem
기존 방법은 느립니다.

## Main Contribution
빠른 알고리즘. [섹션: 서론 | 페이지: 1 | 청크: c001]

## Key Idea
캐싱.

## Method Overview
세 단계. Support mode: empirical

## Evidence
결과.

## Limitations
제한적.
"""
        result = validate_artifact(text, "summary")

        assert result.has_evidence_locator
        assert result.locator_count >= 1

    def test_argument_map_requires_support_mode(self) -> None:
        """argument_map with claims but no support mode produces an error."""
        text = """# Argument Map

## Main Claim
The paper claims that the method outperforms baselines.

## Supporting Claims
The authors show improvement.

## Evidence
Results.

## Assumptions
Standard.

## Logical Flow
A -> B.

[Section: Results | Page: 5 | Chunk: c010]
"""
        result = validate_artifact(text, "argument_map")

        assert result.claim_like_statement_count >= 1
        has_mode_error = any("support mode" in e.lower() for e in result.errors)
        assert has_mode_error


class TestNonGroundedArtifactValidation:
    """Tests for non-grounded artifact types (reading_guide, questions, self_test)."""

    def test_reading_guide_without_locator_can_pass_with_warning(self) -> None:
        """reading_guide without locator passes with at most a warning."""
        text = """# Reading Guide

## Before Reading

### Required background
Machine learning basics.

### Questions to keep in mind
What problem does this paper solve?

## Reading Strategy
Read sections 1, 3, 5 first.

## Section-by-section Goals
Section 1: understand the problem statement.
"""
        result = validate_artifact(text, "reading_guide")

        # No errors for non-grounded type
        locator_errors = [
            e for e in result.errors if "locator" in e.lower()
        ]
        assert len(locator_errors) == 0

    def test_self_test_missing_levels_is_warning(self) -> None:
        """self_test with missing levels produces warnings, not errors."""
        text = """# Self-Test

## Level 1: Basic
What is the main contribution?

## Level 2: Method
Explain the approach.
"""
        result = validate_artifact(text, "self_test")

        # Missing Level 3, Level 4 should be warnings not errors
        assert not result.required_sections_present
        assert len(result.missing_sections) >= 2
        has_section_warning = any("Missing section" in w for w in result.warnings)
        assert has_section_warning
        section_errors = [
            e for e in result.errors if "Missing required section" in e
        ]
        assert len(section_errors) == 0
