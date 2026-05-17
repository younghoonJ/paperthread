"""Argument map agent for reconstructing paper's reasoning structure."""

from paperthread.agents.base import BaseAgent


class ArgumentAgent(BaseAgent):
    """Reconstructs the paper's logical argument structure.

    Maps main claims, supporting claims, evidence, assumptions,
    logical dependencies, weak links, and alternative interpretations.
    """

    agent_name = "argument"
    artifact_type = "argument_map"
    prompt_version = "v1"

    def _build_prompt(self, document_text: str, sections_text: str) -> str:
        """Build argument map generation prompt.

        Parameters:
            document_text: Structured source packet text.
            sections_text: Section structure with claims.

        Returns:
            Complete prompt string.
        """
        system = self._build_system_context()

        return f"""{system}

You are an argument reconstruction agent for academic papers.

Reconstruct the paper's reasoning structure by identifying:
- The main claim/thesis
- Supporting claims that build toward the main claim
- Evidence (empirical, theoretical, numerical, etc.) backing each claim
- Assumptions (explicit and implicit)
- Logical dependencies between claims
- Weak links (claims with insufficient support)
- Alternative interpretations the paper does not consider

## Source Material (with evidence locators):
{sections_text}

## Paper Content:
{document_text[:25000]}

## Output Format (Markdown):

# Argument Map

## Main Claim
(The paper's central thesis in one clear statement)
- Evidence location: (section/page)

## Supporting Claims

### Claim 1: [statement]
- Evidence: (what supports this claim)
- Evidence type: (theoretical / empirical / numerical / simulation /
  statistical / scientific_inference / hybrid / unsupported)
- Location: (section/page)
- Strength: (strong / moderate / weak)
- Depends on: (other claims or assumptions)

### Claim 2: [statement]
...

## Assumptions

### Explicit Assumptions
(Assumptions the paper states clearly)

### Implicit Assumptions
(Assumptions the paper relies on but does not state)

## Logical Flow

```text
[Assumption A] + [Assumption B]
  -> [Claim 1] (supported by: experiment X)
  -> [Claim 2] (supported by: theorem Y)
  -> [Main Claim] (supported by: Claims 1+2)
```

## Weak Links
(Claims whose support is weakest; explain why)

## Alternative Interpretations
(What the evidence could also support that the paper doesn't address)

IMPORTANT:
- Tie EVERY claim to a specific paper location (section, page).
- Avoid generic criticism; be specific about what the evidence does/doesn't show.
- Distinguish between what the paper CLAIMS and what the evidence SUPPORTS.
- Mark agent inferences clearly with [agent inference].
"""
