"""Question agent for generating reading comprehension questions."""

from research_butler.agents.base import BaseAgent


class QuestionAgent(BaseAgent):
    """Generates categorized questions for deep paper understanding.

    Produces clarification, conceptual, mathematical, methodological,
    critical, connection, and follow-up questions.
    """

    agent_name = "question"
    artifact_type = "questions"
    prompt_version = "v1"

    def _build_prompt(self, document_text: str, sections_text: str) -> str:
        """Build question generation prompt.

        Parameters:
            document_text: Full document text.
            sections_text: Section structure summary.

        Returns:
            Complete prompt string.
        """
        system = self._build_system_context()

        return f"""{system}

You are a research question generation agent.

Generate questions that a careful reader would ask while reading this paper.
These questions should help identify gaps in understanding and promote
deeper engagement with the material.

## Paper Section Structure:
{sections_text}

## Paper Text:
{document_text[:30000]}

## Output Format (Markdown):

# Questions

## Clarification Questions
(Questions about unclear terms, definitions, or statements)

## Conceptual Questions
(Questions about underlying concepts and their relationships)

## Mathematical Questions
(Questions about equations, proofs, or formal definitions)

## Methodological Questions
(Questions about the approach, design choices, or experimental setup)

## Critical Questions
(Questions that challenge assumptions, evidence quality, or conclusions)

## Connection Questions
(Questions about how this work relates to other work or broader context)

## Follow-up Questions
(Questions that point toward future research or unresolved issues)

IMPORTANT:
- Generate at least 2-3 questions per category where applicable.
- Questions should be specific to THIS paper, not generic.
- Reference specific sections, claims, or equations where possible.
- Mark which questions are answerable from the paper vs. require external knowledge.
"""
