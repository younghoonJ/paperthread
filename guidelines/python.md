> Confidential & Proprietary | Author: Younghoon | © 2026 Younghoon | AGENTS.md suite internal use only | Updated: 2026-04-19

---

# Python Guidelines (Specification)

---

## 1. Scope

This document defines Python-specific constraints for AI-generated code.  
It extends AGENTS.md and code-style guidelines.

---

## 2. Environment

* **[MUST]** Target Python 3.10+
* **[SHOULD]** Use pip or poetry

---

## 3. Determinism & Execution

* **[MUST]** Avoid non-deterministic behavior
* **[MUST]** Ensure consistent outputs
* **[SHOULD]** Avoid implicit ordering

---

## 4. Type System

* **[MUST]** Use type hints
* **[MUST]** Avoid Any unless justified
* **[SHOULD]** Prefer dataclass / TypedDict
* **[MUST]** Ensure type consistency

---

## 5. Imports

* **[MUST]** Use explicit imports
* **[MUST]** Avoid wildcard imports
* **[MUST]** Use pathlib instead of os.path

---

## 6. Code Structure

* **[MUST]** Follow PEP8 (≤120 chars)
* **[MUST]** Avoid deep nesting
* **[MUST]** Use f-strings

---

## 7. Naming

* **[MUST]** snake_case for variables/functions
* **[MUST]** PascalCase for classes
* **[MUST]** UPPER_CASE for constants

---

## 8. Async & Concurrency

* **[SHOULD]** Prefer parallel execution
* **[MUST]** Avoid blocking in async
* **[SHOULD]** Use asyncio.gather

---

## 9. Error Handling

* **[MUST]** Catch specific exceptions
* **[MUST]** No bare except
* **[MUST]** Provide contextual errors

---

## 10. Logging

* **[MUST]** Use logging, not print

---

## 11. File Handling

* **[MUST]** Use context managers

---

## 12. Configuration

* **[MUST]** No hardcoded secrets
* **[MUST]** Use env variables for all secrets (per `guidelines/security.md` §3.2)

---

## 13. Dependencies

* **[MUST]** Pin core dependencies

---

## 14. Testing

* **[SHOULD]** Use pytest
* **[MUST]** Test core logic
* **[MUST]** For numerical/ML operator tasks, load and follow `guidelines/testing-ml.md` in addition to core testing.

Refer to: `guidelines/testing.md`

---

## 15. Anti-Patterns

* **[MUST NOT]** circular imports

---

## 16. Compliance

Per AGENTS.md Section 10 and the runtime-local counterpart.

---
