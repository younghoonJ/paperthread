"""Equation explanation agent for formal objects in papers."""

from research_butler.agents.base import BaseAgent


class EquationAgent(BaseAgent):
    """Explains equations, definitions, algorithms, and formal objects.

    For each formal object: explains variables, intuition, derivation
    motivation, usage, and common misunderstandings.
    """

    agent_name = "equation"
    artifact_type = "equations"
    prompt_version = "v1"

    def _build_prompt(self, document_text: str, sections_text: str) -> str:
        """Build equation explanation prompt.

        Parameters:
            document_text: Structured source packet text.
            sections_text: Section structure with claims.

        Returns:
            Complete prompt string.
        """
        system = self._build_system_context()

        return f"""{system}

You are a mathematical explanation agent for academic papers.

For each important equation, definition, theorem, or algorithm in the paper:
- Explain what each variable/symbol means
- Explain WHY the equation appears (its motivation)
- Explain the intuition it captures
- Explain how it connects to the method or proof
- Identify what would be easily misunderstood
- Identify what background knowledge is needed

## Source Material (with evidence locators):
{sections_text}

## Paper Content:
{document_text[:25000]}

## Output Format (Markdown):

# Equation Notes

## [Equation/Definition/Theorem Number or Name]

### Original
(Reproduce the equation or formal statement as faithfully as possible)

### Variables
(List each variable/symbol and its meaning)

### Intuition
(What does this equation capture? Plain language explanation)

### Derivation or motivation
(Why does this equation take this form? What leads to it?)

### How it is used
(Where in the paper is this applied? What depends on it?)

### Common misunderstanding
(What might a reader get wrong about this?)

### Prerequisites
(What background is needed to understand this?)

### Evidence location
(Section, page, chunk reference)

---

(Repeat for each important formal object)

IMPORTANT:
- If an equation is not fully recoverable from the parsed text, say so explicitly.
- Do NOT invent equations that are not in the source text.
- Reference specific sections and pages for each equation.
- If variables are defined elsewhere in the paper, note where.
"""
