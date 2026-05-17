"""Base agent and Claude Code CLI integration.

Provides the foundation for all reading agents. Each agent calls
the Claude Code CLI with a structured prompt and parses the response.
Prompts consume structured source packets with chunk IDs, section titles,
page spans, block types, and evidence locators.
"""

import logging
import shutil
import subprocess

from paperthread.config import LLMConfig

logger = logging.getLogger(__name__)


class ClaudeCLIError(Exception):
    """Raised when Claude CLI invocation fails."""


def check_claude_cli(command: str = "claude") -> bool:
    """Verify that Claude Code CLI is available and authenticated.

    Parameters:
        command: The CLI command name.

    Returns:
        True if CLI is available and responding.

    Raises:
        ClaudeCLIError: If CLI is not installed or not authenticated.
    """
    if not shutil.which(command):
        raise ClaudeCLIError(
            f"Claude Code CLI ('{command}') not found. "
            "Please install and authenticate: https://docs.anthropic.com/claude-code"
        )

    try:
        result = subprocess.run(
            [command, "-p", "respond with OK"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        if result.returncode != 0:
            raise ClaudeCLIError(
                f"Claude Code CLI health check failed (exit code {result.returncode}): "
                f"{result.stderr.strip()}"
            )
    except subprocess.TimeoutExpired:
        raise ClaudeCLIError("Claude Code CLI health check timed out (30s)")

    return True


def call_claude(prompt: str, config: LLMConfig) -> str:
    """Call Claude Code CLI with a prompt and return the response.

    Parameters:
        prompt: The full prompt to send.
        config: LLM configuration with command and timeout.

    Returns:
        Response text from Claude.

    Raises:
        ClaudeCLIError: If the CLI call fails or times out.
    """
    try:
        result = subprocess.run(
            [config.command, "-p", prompt],
            capture_output=True,
            text=True,
            timeout=config.timeout,
        )
    except subprocess.TimeoutExpired:
        raise ClaudeCLIError(
            f"Claude Code CLI timed out after {config.timeout}s"
        )

    if result.returncode != 0:
        raise ClaudeCLIError(
            f"Claude Code CLI failed (exit code {result.returncode}): "
            f"{result.stderr.strip()}"
        )

    response = result.stdout.strip()
    if not response:
        raise ClaudeCLIError("Claude Code CLI returned empty response")

    return response


class BaseAgent:
    """Base class for all reading analysis agents.

    Parameters:
        config: LLM configuration.
        output_language: Target output language ('korean' or 'english').
    """

    agent_name: str = "base"
    artifact_type: str = "base"
    prompt_version: str = "v1"

    def __init__(self, config: LLMConfig, output_language: str = "korean") -> None:
        self._config = config
        self._output_language = output_language

    def _build_system_context(self) -> str:
        """Build the common grounding rules for all agents.

        Includes evidence locator format, support-mode labels, and the
        Paper Facts vs Agent Inferences rule.

        Returns:
            System context string.
        """
        lang_instruction = (
            "Respond in Korean." if self._output_language == "korean"
            else "Respond in English."
        )

        return (
            f"{lang_instruction}\n\n"
            "## Grounding Rules\n\n"
            "You must distinguish between:\n"
            "1. [Paper Fact] — What is explicitly stated in the paper.\n"
            "2. [Agent Inference] — What you infer from the paper content.\n"
            "3. [Background] — What is general background knowledge.\n"
            "4. [Unresolved] — What is uncertain or requires verification.\n\n"
            "Mark each substantive claim with the appropriate label.\n\n"
            "## Support Mode Labels\n\n"
            "When referencing paper claims, classify support as one of:\n"
            "- theoretical: supported by formal proof or theorem\n"
            "- empirical: supported by experiments or observations\n"
            "- numerical: supported by computational results or benchmarks\n"
            "- simulation: supported by simulation-based evidence\n"
            "- statistical: supported by statistical tests or significance\n"
            "- scientific_inference: inferred from cited or stated facts\n"
            "- hybrid: supported by multiple evidence types\n"
            "- unsupported: claimed without evidence\n\n"
            "## Evidence Locator Format\n\n"
            "When citing paper content, use this format:\n"
            "[Section: <title> | Page: <N> | Chunk: <chunk_id>]\n\n"
            "## Claim-Evidence Map (REQUIRED for grounded artifacts)\n\n"
            "At the end of your output, include a Claim-Evidence Map table:\n\n"
            "## Claim-Evidence Map\n\n"
            "| Claim | Support Mode | Evidence Locator | Status |\n"
            "|---|---|---|---|\n"
            "| <claim summary> | <mode> | [Section: X | Page: N | Chunk: id] "
            "| Paper Fact / Agent Inference / Unresolved |\n\n"
            "If no grounded claims are available, include:\n"
            "## Claim-Evidence Map\n"
            "No grounded claims were available from the provided source chunks.\n\n"
            "## Prohibitions\n\n"
            "- Do NOT invent claims, definitions, results, or equations.\n"
            "- Do NOT fabricate section, figure, table, or equation references.\n"
            "- If the provided text is insufficient, say so clearly.\n"
            "- Use ONLY the source chunks provided below as evidence.\n"
        )

    def _build_prompt(self, document_text: str, sections_text: str) -> str:
        """Build the full prompt. Subclasses must override.

        Parameters:
            document_text: Full document text or relevant excerpt.
            sections_text: Section structure summary.

        Returns:
            Complete prompt string.

        Raises:
            NotImplementedError: If not overridden by subclass.
        """
        raise NotImplementedError("Subclasses must implement _build_prompt")

    def run(self, document_text: str, sections_text: str) -> str:
        """Execute the agent and return generated content.

        Parameters:
            document_text: Full document text or relevant excerpt.
            sections_text: Section structure summary.

        Returns:
            Generated markdown content.

        Raises:
            ClaudeCLIError: If CLI call fails.
        """
        prompt = self._build_prompt(document_text, sections_text)
        logger.info(f"Running {self.agent_name} agent...")
        response = call_claude(prompt, self._config)
        logger.info(f"{self.agent_name} agent completed ({len(response)} chars)")
        return response
