"""Reading guide agent for producing reading strategy."""

from research_butler.agents.base import BaseAgent


class ReadingGuideAgent(BaseAgent):
    """Generates a reading guide to help the reader approach the paper.

    Provides required background, reading order, section goals,
    and post-reading checklist.
    """

    agent_name = "reading_guide"
    artifact_type = "reading_guide"
    prompt_version = "v1"

    def _build_prompt(self, document_text: str, sections_text: str) -> str:
        """Build reading guide generation prompt.

        Parameters:
            document_text: Full document text.
            sections_text: Section structure summary.

        Returns:
            Complete prompt string.
        """
        system = self._build_system_context()

        return f"""{system}

You are a research reading guide.

Your task is NOT to summarize the paper.
Your task is to help the reader deeply understand the paper by guiding
HOW to read it — what to focus on, what background to have, and what
to verify after reading.

## Paper Section Structure:
{sections_text}

## Paper Text:
{document_text[:30000]}

## Output Format (Markdown):

# Reading Guide

## Before Reading

### Required background
(What concepts, methods, or fields should the reader know beforehand?)

### Important terms
(Key terms that will appear frequently — brief definitions)

### Questions to keep in mind
(3-5 guiding questions to hold while reading)

## Recommended Reading Strategy
(Suggested order — which sections to read first, what can be skimmed initially)

## Section-by-section Goals
(For each major section: what the reader should understand after reading it)

## After Reading Checklist
(What the reader should be able to explain after completing the paper)

IMPORTANT:
- Separate explicit paper content from your reading advice.
- Do not merely list section titles; explain what to look for.
- Provide actionable guidance, not generic advice.
"""
