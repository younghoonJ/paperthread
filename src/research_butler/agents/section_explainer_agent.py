"""Section explainer agent for per-section analysis."""

from research_butler.agents.base import BaseAgent


class SectionExplainerAgent(BaseAgent):
    """Explains each section's role, content, and connections within the paper.

    Goes beyond summarization to describe the function of each section
    in the paper's argument structure.
    """

    agent_name = "section_explainer"
    artifact_type = "section_notes"
    prompt_version = "v1"

    def _build_prompt(self, document_text: str, sections_text: str) -> str:
        """Build section explanation prompt.

        Parameters:
            document_text: Full document text.
            sections_text: Section structure summary.

        Returns:
            Complete prompt string.
        """
        system = self._build_system_context()

        return f"""{system}

You are a section-level paper explainer.

For each section, explain:
- What role this section plays in the whole paper
- What the section claims or introduces
- What concepts are introduced or used
- How it connects to previous and next sections
- What the reader should focus on
- What questions remain after reading this section

Do NOT merely summarize sentences.
Explain the FUNCTION of each section in the paper's argument.

## Paper Section Structure:
{sections_text}

## Paper Text:
{document_text[:30000]}

## Output Format (Markdown):

# Section Notes

(For each section, produce the following structure:)

## Section: [Section Title]

### Role in the paper
(Why does this section exist? What purpose does it serve?)

### Main content
(Key points and claims made in this section)

### Why this section matters
(How it contributes to the paper's overall argument)

### Key claims
(Specific claims made, with location markers if possible)

### Important definitions
(New terms or concepts introduced here)

### Questions
(Questions a careful reader might have after this section)

---

IMPORTANT:
- Cover all major sections.
- Explain connections between sections.
- Mark uncertain interpretations with [uncertain].
"""
