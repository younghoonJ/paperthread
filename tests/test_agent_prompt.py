"""Tests for agent prompt contract alignment."""

from research_butler.agents.base import BaseAgent
from research_butler.config import LLMConfig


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
