"""Summary agent for generating paper overview."""

from paperthread.agents.base import BaseAgent


class SummaryAgent(BaseAgent):
    """Generates a structured summary of the paper.

    Output includes: TL;DR, Problem, Key Idea, Method, Results,
    Limitations, and significance.
    """

    agent_name = "summary"
    artifact_type = "summary"
    prompt_version = "v1"

    def _build_prompt(self, document_text: str, sections_text: str) -> str:
        """Build summary generation prompt.

        Parameters:
            document_text: Full document text.
            sections_text: Section structure summary.

        Returns:
            Complete prompt string.
        """
        system = self._build_system_context()

        return f"""{system}

You are a research paper summarizer focused on deep understanding.

Your task is NOT to produce a shallow abstract-level summary.
Your task is to produce a structured summary that helps the reader
understand what this paper does, why it matters, and what its limits are.

## Paper Section Structure:
{sections_text}

## Paper Text:
{document_text[:30000]}

## Output Format (Markdown):

# Summary

## TL;DR
(2-3 sentences capturing the core contribution)

## Problem
(What problem does this paper address? What gap exists?)

## Main Contribution
(What is the paper's primary contribution?)

## Key Idea
(The core insight or approach, explained clearly)

## Method Overview
(High-level description of the method/approach)

## Evidence
(What evidence supports the claims? Key results.)

## Limitations
(Acknowledged or apparent limitations)

## One-sentence reconstruction
(Restate the paper's main message in one sentence)

## What I should remember
(Key takeaways worth retaining)

## Claim-Evidence Map

| Claim | Support Mode | Evidence Locator | Status |
|---|---|---|---|
| (main claim 1) | empirical/theoretical/... | [Section: X | Page: N | Chunk: id] | Paper Fact |
| ... | ... | ... | ... |

IMPORTANT:
- Do not compress too aggressively; preserve key concepts.
- Do not present background knowledge as paper claims.
- Mark anything uncertain with [Unresolved] tag.
- The Claim-Evidence Map is REQUIRED. Include at least the main claims.
"""
