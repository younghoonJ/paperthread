"""Tests for rule-based quality scoring."""

from unittest.mock import MagicMock

import pytest

from research_butler.config import QualityConfig
from research_butler.evals.quality_scorer import (
    _check_malformed,
    _check_section_coverage,
    evaluate_artifact,
)


@pytest.fixture
def quality_config() -> QualityConfig:
    return QualityConfig(
        groundedness_threshold=0.80,
        section_coverage_threshold=0.90,
        publish_threshold=0.70,
        low_confidence_threshold=0.50,
        similarity_threshold=0.78,
        keyword_overlap_threshold=0.30,
    )


class TestCheckSectionCoverage:
    """Tests for section coverage checking."""

    def test_full_coverage_summary(self) -> None:
        """Summary with all required sections gets 1.0 coverage."""
        text = """# Summary
## TL;DR
stuff
## Problem
stuff
## Main Contribution
stuff
## Key Idea
stuff
## Method Overview
stuff
## Evidence
stuff
## Limitations
stuff
"""
        score = _check_section_coverage(text, "summary")
        assert score == 1.0

    def test_partial_coverage(self) -> None:
        """Missing sections reduce coverage score."""
        text = """# Summary
## TL;DR
something
## Problem
something
"""
        score = _check_section_coverage(text, "summary")
        assert 0.0 < score < 1.0

    def test_unknown_artifact_type_returns_full(self) -> None:
        """Unknown artifact type defaults to 1.0 coverage."""
        score = _check_section_coverage("anything", "unknown_type")
        assert score == 1.0


class TestCheckMalformed:
    """Tests for malformed response detection."""

    def test_empty_text_is_malformed(self) -> None:
        """Empty text is malformed."""
        assert _check_malformed("", "summary") is True

    def test_no_headings_is_malformed(self) -> None:
        """Text without markdown headings is malformed."""
        assert _check_malformed("just plain text here " * 20, "summary") is True

    def test_short_text_is_malformed(self) -> None:
        """Very short text is malformed."""
        assert _check_malformed("# Title\nshort", "summary") is True

    def test_valid_markdown_is_not_malformed(self) -> None:
        """Well-formed markdown with headings passes."""
        text = "# Title\n\n" + "Content paragraph. " * 30
        assert _check_malformed(text, "summary") is False


class TestEvaluateArtifact:
    """Tests for full artifact evaluation."""

    def test_good_artifact_publishes(self, quality_config: QualityConfig) -> None:
        """A well-formed artifact with good coverage publishes."""
        text = """# Summary

## TL;DR
The paper proposes a method.

## Problem
Existing methods are slow.

## Main Contribution
A faster algorithm.

## Key Idea
Use caching to avoid recomputation.

## Method Overview
The method has three steps.

## Evidence
Table 1 shows improvements.

## Limitations
Only tested on small datasets.
"""
        mock_store = MagicMock()
        mock_store.query.return_value = []

        score = evaluate_artifact(
            text, "summary", "doc_1", mock_store, quality_config
        )

        assert score.section_coverage == 1.0
        assert score.malformed_response is False
        assert score.publish_decision in ("publish", "low_confidence")

    def test_empty_artifact_is_suppressed(self, quality_config: QualityConfig) -> None:
        """An empty artifact is suppressed."""
        mock_store = MagicMock()
        mock_store.query.return_value = []

        score = evaluate_artifact(
            "", "summary", "doc_1", mock_store, quality_config
        )

        assert score.malformed_response is True
        assert score.publish_decision == "suppressed"

    def test_no_claim_korean_artifact_not_published(
        self, quality_config: QualityConfig
    ) -> None:
        """Korean artifact with no detectable claims must NOT publish for key types."""
        # Simulates a Korean summary with good section coverage but no claim markers
        text = """# Summary

## TL;DR
이 논문은 새로운 방법을 소개합니다.

## Problem
기존 방법은 느립니다.

## Main Contribution
더 빠른 알고리즘을 제시합니다.

## Key Idea
캐싱을 사용하여 재계산을 피합니다.

## Method Overview
방법은 세 단계로 구성됩니다.

## Evidence
성능이 크게 향상되었습니다.

## Limitations
소규모 데이터셋에서만 테스트했습니다.
"""
        mock_store = MagicMock()
        mock_store.query.return_value = []

        score = evaluate_artifact(
            text, "summary", "doc_1", mock_store, quality_config
        )

        # No claim markers detected → must NOT be "publish"
        assert score.publish_decision == "low_confidence"

    def test_no_claim_reading_guide_can_publish(
        self, quality_config: QualityConfig
    ) -> None:
        """reading_guide and self_test are not grounded artifact types and can publish."""
        text = """# Reading Guide

## Before Reading

### Required background
Machine learning basics.

### Questions to keep in mind
What problem does this solve?

## Reading Strategy
Read sections 1, 3, 5 first.

## Section-by-section Goals
Section 1: understand problem.
"""
        mock_store = MagicMock()
        mock_store.query.return_value = []

        score = evaluate_artifact(
            text, "reading_guide", "doc_1", mock_store, quality_config
        )

        # reading_guide is NOT a grounded artifact type, so can publish
        assert score.publish_decision == "publish"
