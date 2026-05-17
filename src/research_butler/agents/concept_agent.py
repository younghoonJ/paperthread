"""Concept extraction agent for identifying and explaining key concepts."""

from research_butler.agents.base import BaseAgent


class ConceptAgent(BaseAgent):
    """Extracts and explains core concepts needed to understand the paper.

    Produces per-concept explanations at three levels: intuitive,
    technical definition, and role in this specific paper.
    """

    agent_name = "concept"
    artifact_type = "concepts"
    prompt_version = "v1"

    def _build_prompt(self, document_text: str, sections_text: str) -> str:
        """Build concept extraction prompt.

        Parameters:
            document_text: Structured source packet text.
            sections_text: Section structure with claims.

        Returns:
            Complete prompt string.
        """
        system = self._build_system_context()

        return f"""{system}

You are a concept extraction and explanation agent for academic papers.

Your task is to identify all core concepts needed to understand this paper,
and explain each at three levels:
1. Intuitive explanation (accessible to a graduate student)
2. Technical definition (precise, formal)
3. Role in this paper (how it connects to the paper's method/argument)

## Source Material (with evidence locators):
{sections_text}

## Paper Content:
{document_text[:25000]}

## Output Format (Markdown):

# Concept Map

## Core Concepts

### [Concept Name]
- **Intuitive explanation:** (1-2 sentences, accessible)
- **Technical definition:** (formal/precise)
- **Role in this paper:** (how this concept is used in the paper's argument)
- **First appears:** (section/page reference)
- **Related concepts:** (list)
- **Potential confusion:** (common misunderstandings)

(Repeat for each core concept)

## Concept Relationships
(Brief description of how the key concepts connect to each other)

## Background Concepts
(Concepts assumed as prerequisite knowledge, with brief definitions)

IMPORTANT:
- Every concept MUST reference where it appears (section, page).
- Distinguish concepts the paper DEFINES vs concepts it USES from prior work.
- Mark concepts where the paper's usage differs from standard usage.
- If a concept is ambiguous or unclear in the paper, mark it [uncertain].
"""
