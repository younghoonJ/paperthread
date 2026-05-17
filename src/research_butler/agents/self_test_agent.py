"""Self-test agent for comprehension verification."""

from research_butler.agents.base import BaseAgent


class SelfTestAgent(BaseAgent):
    """Generates multi-level self-test questions to verify understanding.

    Tests range from basic comprehension to critical analysis,
    helping the reader discover gaps in their understanding.
    """

    agent_name = "self_test"
    artifact_type = "self_test"
    prompt_version = "v1"

    def _build_prompt(self, document_text: str, sections_text: str) -> str:
        """Build self-test generation prompt.

        Parameters:
            document_text: Full document text.
            sections_text: Section structure summary.

        Returns:
            Complete prompt string.
        """
        system = self._build_system_context()

        return f"""{system}

You are a research comprehension examiner.

Generate questions that test whether the reader TRULY understands the paper.
The questions should help the reader discover gaps in their understanding.
Do NOT generate trivial recall questions.

## Paper Section Structure:
{sections_text}

## Paper Text:
{document_text[:30000]}

## Output Format (Markdown):

# Self-Test

## Level 1: Basic Understanding
(Can the reader state what the paper does?)

1. What problem does this paper address?
2. What is the main contribution?
3. What are the key inputs and outputs of the proposed method?

## Level 2: Method Understanding
(Can the reader explain HOW the method works?)

1. Explain the core method in your own words.
2. What are the key assumptions made?
3. Why is each major component necessary?

## Level 3: Deep Understanding
(Can the reader reason about implications and edge cases?)

1. What would break if assumption X did not hold?
2. How would the method behave in scenario Y?
3. What are the computational/practical trade-offs?

## Level 4: Critical Understanding
(Can the reader evaluate the work's strengths and weaknesses?)

1. Which claim is least supported by evidence?
2. What experiment or analysis would you add?
3. How does this compare to alternative approaches?

## Level 5: Synthesis
(Can the reader connect and extend the work?)

1. How does this relate to [related concept]?
2. What would you change to apply this to a different domain?
3. What is the most important open question this work leaves?

IMPORTANT:
- Generate 3-5 questions per level.
- Questions MUST be specific to this paper's content.
- Include expected key points in the answer (hidden hints).
- Higher levels should require deeper engagement, not just more detail.
"""
