"""Tests for agent prompt contract alignment."""

import re

from paperthread.agents.argument_agent import ArgumentAgent
from paperthread.agents.base import BaseAgent
from paperthread.agents.concept_agent import ConceptAgent
from paperthread.agents.equation_agent import EquationAgent
from paperthread.agents.question_agent import QuestionAgent
from paperthread.agents.reading_guide_agent import ReadingGuideAgent
from paperthread.agents.section_explainer_agent import SectionExplainerAgent
from paperthread.agents.self_test_agent import SelfTestAgent
from paperthread.agents.summary_agent import SummaryAgent
from paperthread.config import LLMConfig

# Deprecated mode labels that must not appear as support mode instructions
DEPRECATED_MODE_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"support mode:\s*formal_proof", re.IGNORECASE),
    re.compile(r"support mode:\s*experimental\b", re.IGNORECASE),
    re.compile(r"support mode:\s*cited\b", re.IGNORECASE),
    re.compile(r"support mode:\s*assumed\b", re.IGNORECASE),
    re.compile(r"support mode:\s*stated\b", re.IGNORECASE),
    re.compile(r"support mode:\s*implied\b", re.IGNORECASE),
    re.compile(r"evidence type:.*formal_proof", re.IGNORECASE),
    re.compile(r"evidence type:.*\bexperimental\b.*\bcited\b", re.IGNORECASE),
]

ALL_AGENT_CLASSES = [
    SummaryAgent,
    ReadingGuideAgent,
    SectionExplainerAgent,
    ConceptAgent,
    EquationAgent,
    ArgumentAgent,
    QuestionAgent,
    SelfTestAgent,
]


def _make_config() -> LLMConfig:
    return LLMConfig(provider="claude_cli", command="claude", timeout=300)


class TestBaseAgentPrompt:
    """Tests for base agent system context prompt content."""

    def test_support_mode_labels_match_contract(self) -> None:
        """Prompt contains contract-defined support mode labels."""
        agent = BaseAgent(_make_config(), "english")
        context = agent._build_system_context()

        contract_modes = [
            "theoretical",
            "empirical",
            "numerical",
            "simulation",
            "statistical",
            "scientific_inference",
            "hybrid",
            "unsupported",
        ]
        for mode in contract_modes:
            assert mode in context, f"Missing support mode '{mode}' in prompt"

    def test_prompt_does_not_contain_old_support_modes(self) -> None:
        """Prompt must NOT contain deprecated support mode labels."""
        agent = BaseAgent(_make_config(), "english")
        context = agent._build_system_context()

        deprecated_modes = [
            "- stated:",
            "- implied:",
            "- experimental:",
            "- formal_proof:",
            "- cited:",
            "- assumed:",
        ]
        for mode in deprecated_modes:
            assert mode not in context, (
                f"Deprecated support mode '{mode}' still in prompt"
            )

    def test_prompt_contains_evidence_locator_format(self) -> None:
        """Prompt includes the evidence locator citation format."""
        agent = BaseAgent(_make_config(), "korean")
        context = agent._build_system_context()

        assert "[Section:" in context
        assert "Page:" in context
        assert "Chunk:" in context

    def test_prompt_contains_paper_fact_vs_inference_rule(self) -> None:
        """Prompt distinguishes Paper Fact, Agent Inference, Unresolved."""
        agent = BaseAgent(_make_config(), "english")
        context = agent._build_system_context()

        assert "[Paper Fact]" in context
        assert "[Agent Inference]" in context
        assert "[Unresolved]" in context

    def test_prompt_prohibits_fabrication(self) -> None:
        """Prompt explicitly prohibits inventing references."""
        agent = BaseAgent(_make_config(), "english")
        context = agent._build_system_context()

        assert "Do NOT invent" in context
        assert "Do NOT fabricate" in context

    def test_prompt_contains_claim_evidence_map(self) -> None:
        """Prompt requires Claim-Evidence Map table."""
        agent = BaseAgent(_make_config(), "english")
        context = agent._build_system_context()

        assert "Claim-Evidence Map" in context


class TestAllAgentPromptsNoDeprecatedModes:
    """Verify no agent prompt uses deprecated support mode labels."""

    def test_no_deprecated_support_modes_in_any_agent(self) -> None:
        """All agent _build_prompt() outputs must not use deprecated modes."""
        cfg = _make_config()
        dummy_text = "Sample document text for testing."
        dummy_sections = "1. [Introduction] — Sample section."

        for agent_cls in ALL_AGENT_CLASSES:
            agent = agent_cls(cfg, "english")
            prompt = agent._build_prompt(dummy_text, dummy_sections)

            for pattern in DEPRECATED_MODE_PATTERNS:
                match = pattern.search(prompt)
                assert match is None, (
                    f"{agent_cls.__name__} prompt contains deprecated "
                    f"mode: '{match.group()}'"
                )
