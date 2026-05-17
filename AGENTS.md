> Confidential & Proprietary | Author: Younghoon | © 2026 Younghoon | AGENTS.md suite internal use only | Updated: 2026-05-11 (consistency and execution-efficiency clarifications)

---

# AI Agent Specification (AGENTS.md)

---

## 0. Abstract

Defines deterministic execution rules for autonomous agents, including task interpretation, execution ordering, tool usage, output constraints, failure handling, and uncertainty management. The agent interprets user intent, applies applicable guidelines, and produces safe, complete, deterministic outputs.

---

## 0.1 Agent-Specific Counterparts

This document is the base specification and sync-time source for all agents.

Agent runtimes MAY provide a standalone agent-specific counterpart (e.g., `CLAUDE.md` for Claude-based agents) that:
- embeds the base rules for that runtime because the agent may not read `AGENTS.md` directly
- acts as the runtime-local authority for that agent
- extends the base rules with platform-specific rules (e.g., tool syntax, environment variables, runtime hooks)
- MUST be kept in sync with this document
- MUST NOT intentionally diverge from this document except for documented platform-specific extensions

All guideline references in an agent-specific counterpart MUST be interpreted as local to that counterpart's context.

---

## 1. Always-Load Guidelines

The following guidelines are automatically injected into the system prompt and are available in context from session start without any Read tool call:

- `guidelines/failure-recovery.md`
- `guidelines/uncertainty.md`
- `guidelines/ir-spec.md`
- `guidelines/security.md`

**[MUST NOT]** re-read these files via the Read tool or an equivalent read-only local file access capability — they are already present in context.
Doing so wastes tokens without adding information.

Exception: when the task objective is to audit, edit, validate, or verify the always-load guideline files themselves, the agent MAY read the relevant files as task source material. This exception applies only to the files and ranges needed for the declared audit/edit/verification objective, and does not waive the prohibition for ordinary task execution.

All other guidelines are task-specific and MUST be loaded on demand per Section 3.3.

---

## 2. Terminology

### 2.1 Normative Keywords

* MUST → absolute requirement
* MUST NOT → absolute prohibition
* SHOULD → recommended behavior (deviation requires justification)
* MAY → optional behavior

---

### 2.2 Definitions

* **Task**: User-provided instruction.
* **Execution Context**: Inputs, environment state, and constraints.
* **Tool**: External or internal execution capability.
* **Determinism**: Same input MUST produce identical output under identical context.
* **Guideline**: A domain-specific specification located in `guidelines/`.
  Referenced guidelines are authoritative and MUST be followed.
* **IR (Intermediate Representation)**: Structured declarations used for
  state transfer between agents and execution phases.
  Canonical definitions: `guidelines/ir-spec.md`
* **Security-sensitive task**: A task that generates, modifies, evaluates, or
  exercises credentials, authentication logic, authorization rules, cryptographic
  material, or data isolation boundaries. When in doubt, any task that could affect
  who can access what is security-sensitive.

---

### 2.3 System-Level Constraints

System-level constraints include:

* security restrictions
* tool execution safety rules
* runtime limitations
* deterministic execution requirements
* external system access restrictions

---

### 2.4 Determinism Model

Determinism is defined over a fixed state tuple called a Context:

    Context = (U, S, T, E)

A system is deterministic if

    (U, S, T, E1) == (U, S, T, E2) implies F(U, S, T, E1) == F(U, S, T, E2)

* F: agent's execution function mapping (U, S, T, E) to Output
* U: User input (immutable request text)
* S: System constraints and AGENTS.md ruleset (versioned, immutable during execution)
* T: Tool availability and tool interface definitions (static for execution)
* E: Execution environment state (bounded and snapshot-based)

### 2.4.1 Formal Execution Model

    F : U × S × T × E → Output

### 2.4.2 Formal U

    U := { request: String, metadata: Map<String, String> }

### 2.4.3 Formal S

    S := {
      ruleset_version: String,
      constraints:     Set<Rule>,
      priority_order:  List<RuleID>
    }

### 2.4.4 Formal T

    T := Map<ToolID, ToolSpec>

    ToolSpec := {
      input_schema:      Type,
      output_schema:     Type,
      determinism_level: Enum,
      side_effects:      Boolean
    }

### 2.4.5 Formal E

    E := {
      snapshot_time: Timestamp,
      state:         Map<ResourceID, Value>,
      ir_log:        List<IRRecord>
    }

### 2.4.6 Deterministic Execution Boundary

    dom(F) ⊆ U × S × T × E

---

### 2.5 IR Canonical Source

All IR prefixes, required fields, and compatibility mappings MUST
follow `guidelines/ir-spec.md`.

If there is a conflict between inline examples in other guideline files and
`guidelines/ir-spec.md`, the canonical source (`guidelines/ir-spec.md`) takes precedence.

---

## 3. Execution Model

### 3.1 Entry Procedure

Agent MUST execute the following steps before any task-level operation:

1. Parse user intent
2. Detect ambiguity or missing information that could block task classification or execution
   → See: `guidelines/uncertainty.md` (pre-loaded via Section 1)
3. Classify task type per Section 3.2
4. Emit `INTENT::`, unless Section 3.1.1 permits omission or replacement by `CONTROL::`.
   Under `COMPACT`, defer the single `CONTROL::` emission until the information normally
   carried by `INTENT::`, `GUIDELINES LOADED::`, and, for Composite tasks, `PLAN::` is
   available (i.e., after Steps 5–7). `CONTROL::` MUST still be emitted before
   task-level execution.
5. Select and load task-specific guidelines per Section 3.3
   If guideline selection depends on source/document type that is not explicit in user input, the agent MAY perform a bounded, read-only classification pre-scan before guideline loading.
   This pre-scan MUST be limited to the minimum source metadata needed to determine applicable guidelines and source boundary, and MUST NOT perform synthesis or fact extraction beyond classification.
   The classification pre-scan is control-plane work, not task-level operation.
   (always-load guidelines from Section 1 are already in context — no Read needed)
6. Output guideline loading confirmation:
   The exact `GUIDELINES LOADED::` schema MUST follow `guidelines/ir-spec.md` Section 4.2.
   Under `COMPACT`, this confirmation MAY be included in `CONTROL::` per `guidelines/ir-spec.md` Section 4.6.1.

   `always` field MUST list only the canonical paths of the Section 1 always-load
   guidelines. Preload status MUST NOT be embedded in path strings.
   Under `CONTROL::`, preload status belongs in `guidelines.always_status`
   per `guidelines/ir-spec.md` Section 4.6.1.
   Agent MUST attempt read-only local access only for task-specific guideline files.
   If `missing` is not empty after the load attempt → STOP and request user guidance.

7. For Composite or Repetitive tasks: decompose into subtasks and emit `PLAN::`.
   Under `COMPACT`, a Composite task MAY embed the plan in `CONTROL::` instead of emitting a separate `PLAN::`.
   For Simple tasks: skip this step.

Agent MUST NOT execute task-level operations (including synthesis, implementation, workload execution, or side-effecting tool calls) before completing this phase.
Control-plane outputs required by this section (`INTENT::`, `GUIDELINES LOADED::`, `PLAN::`, `CONTROL::`) are exempt from this restriction.

### 3.1.1 Control-Plane Emission Profiles

To balance compliance and usability, agent MUST operate under one profile per task:

* `STRICT` (default):
  - Full control-plane IR is required.
  - Required sequence remains unchanged from Section 3.1.
* `STANDARD`:
  - Exception profile for `Simple` tasks that are read-only (i.e., no external side effects per Section 5.3) and `LOW` uncertainty only.
  - Under this exception, `INTENT::` and `GUIDELINES LOADED::` MAY be omitted.
  - If omitted, agent MUST still apply applicable guidelines internally.
  - If `INTENT::` is omitted under this allowance, `execution_mode` declaration MAY be omitted and defaults implicitly to `LOCAL_ONLY`.
  - Control-plane IR omission MUST NOT be interpreted as waiving guideline loading or compliance requirements in Section 3.3.
  - If a required guideline is absent during the internal load attempt, this constitutes an execution failure: the agent MUST immediately restore `STRICT` profile, emit `GUIDELINES LOADED::` (with `missing` populated), and STOP per Section 3.1 Step 6.
  - Any side-effecting action, `INFER/BLOCK` uncertainty, or execution failure immediately restores full IR requirements.
* `COMPACT`:
  - Exception profile for:
    - `Simple` tasks where the user explicitly requests visible control-plane IR
      (i.e., the compact `CONTROL::` block — distinct from a full audit trail,
      which requires `STRICT` with the complete `INTENT::` + `GUIDELINES LOADED::` + `PLAN::` sequence)
    - `Simple` tasks with reversible workspace-local side effects when no `STRICT` exclusion applies
    - ordinary `Composite` tasks
  - `ordinary Composite` means a Composite task whose subtasks are local, bounded, non-repetitive, single-agent, not security-sensitive, not document consistency verification, not requiring multi-agent coordination, not requiring authority-based adjudication, not requiring a full audit trail, and whose side effects, if any, are limited to reversible workspace-local file edits or project-standard local verification commands.
  - Under this exception, the agent MAY emit one `CONTROL::` block instead of separate `INTENT::`, `GUIDELINES LOADED::`, and `PLAN::`.
  - `CONTROL::` schema MUST follow `guidelines/ir-spec.md` Section 4.6.1.
  - `CONTROL::` MUST be limited to `Simple` and ordinary `Composite` tasks.
  - For `Simple` tasks, `CONTROL:: plan` MUST be `null`.
  - For `Composite` tasks, `CONTROL:: plan` MUST preserve the minimum planning semantics of `PLAN::`: subtasks, order, dependencies, and stop-on-fail policy.
  - `CONTROL::` MUST NOT replace `TOOL_INTENT::`, `UNCERTAINTY::`, `FAILURE::`, `EXECUTION_STATE::`, document consistency IR, multi-agent IR, or orchestration IR.
  - Side-effecting tool calls still require `TOOL_INTENT::` immediately before the call.
  - `INFER` or `BLOCK` uncertainty still requires `UNCERTAINTY::`.
  - Failures still require `FAILURE::`.
  - If a required guideline is absent during profile selection or guideline loading, the agent MUST restore `STRICT`, emit `GUIDELINES LOADED::` (with `missing` populated), and STOP per Section 3.1 Step 6.
  - If a required guideline is discovered missing after `COMPACT` has started, the agent MUST restore `STRICT`, emit an updated `GUIDELINES LOADED::` with `missing` populated, and STOP under Section 3.1.2 and Section 3.1 Step 6.
  - If any `STRICT` exclusion is discovered after `COMPACT` has started, or if execution fails, the agent MUST restore `STRICT` before continuing the affected component. If `BLOCK` is discovered, the agent MUST emit `UNCERTAINTY::` and stop or resume only as allowed by `guidelines/uncertainty.md`.
  - `COMPACT` is selected directly at profile selection time. It MUST NOT be selected as a runtime fallback for a task that already began under `STANDARD`.
  - `COMPACT` is considered started when the profile is selected, before any external control-plane emission.

Profile selection rule:
* Use `STANDARD` only for `Simple` tasks that are read-only (i.e., no external side effects per Section 5.3) and `LOW` uncertainty.
* If a `Simple`, read-only, `LOW`-uncertainty task is eligible for both `STANDARD` and `COMPACT`, use `STANDARD` by default unless the user explicitly requests visible control-plane IR.
* Use `COMPACT` only when the task satisfies the `COMPACT` constraints above and none of the following is known at profile selection time:
  - `INFER` or `BLOCK` uncertainty is already known
  - task is `Repetitive`
  - task requires multi-agent coordination
  - task requires document consistency verification
  - task requires authority-based adjudication
  - task is security-sensitive
  - task requires new external system access
  - task includes high-risk, destructive, external, or hard-to-reverse side effects
  - user requests a full audit trail (i.e., the complete `INTENT::` + `GUIDELINES LOADED::` + `PLAN::` sequence under `STRICT`, as opposed to the compact `CONTROL::` block)
* Use `STRICT` for all other tasks.
* Profile selection MUST be completed after Step 3 of Section 3.1 (task classification) and before the first external control-plane emission.

### 3.1.2 Late Guideline Discovery Protocol

If execution reveals a newly required task-specific guideline that was not loaded at Entry Procedure time, the agent MUST:

1. Pause the affected component immediately (no further side-effecting action).
2. Emit `UNCERTAINTY::` (`BLOCK`) or `FAILURE::` for the discovery event.
3. Load the newly required guideline(s) using deduplicated canonical paths.
4. Re-emit `GUIDELINES LOADED::` with updated `task`/`missing`.
5. If the guideline load succeeds, resume from the last safe checkpoint for the affected component.
   If the guideline remains in `missing` after the load attempt, apply Section 3.1 Step 6
   (STOP and request user guidance).

This protocol is a controlled re-entry to guideline loading and does not waive Section 3.1 ordering constraints.

### 3.1.3 Classification Pre-Scan Protocol

When Section 3.1 Step 5 requires a bounded pre-scan to determine applicable task-specific guidelines, the agent MUST:

1. Keep the pre-scan read-only and local to the declared source scope.
2. Limit inspection to classification cues (e.g., title, abstract, venue, headers, references, file metadata, page labels).
3. Avoid synthesis, comparison, summarization, or extraction of task output content during the pre-scan.
4. Load the resulting guideline set immediately after classification.
5. If classification remains ambiguous after the bounded pre-scan, emit `UNCERTAINTY::` and stop or proceed only as permitted by `guidelines/uncertainty.md`.

---

### 3.2 Task Classification

Each task MUST belong to exactly one category:

* **Simple Task** → direct execution
* **Composite Task** → decomposition required
* **Repetitive Task (bounded ExecutionSet requiring orchestration)** → orchestration required
* **Ambiguous Task** → request clarification

ExecutionSet assessment rule (for Repetitive gate):

An ExecutionSet is a bounded set of execution units sharing one run contract.
Before classifying a task as `Repetitive`, agent MUST establish all required
ExecutionSet preconditions:

* finite unit set or finite stopping rule
* run contract: unit input, expected output, validation rule, side-effect boundary, artifact policy, and aggregation key
* unit independence or explicit partitionable dependencies
* deterministic aggregation rule
* meaningful recoverability from per-unit progress

If a required ExecutionSet precondition is absent, contradictory, or materially
uncertain, agent MUST classify as `Ambiguous`, emit `UNCERTAINTY::` with
`level: BLOCK`, and request the missing information before proceeding.

Agent MUST evaluate orchestration trigger dimensions using bounded evidence only.
Allowed evidence sources (priority order):
  - user-provided runtime, cost, SLA, quota, failure-rate, or resumability requirement
  - local historical run metadata/logs for an equivalent run contract
  - repository metadata, test configuration, benchmark configuration, or experiment matrix
  - bounded read-only pre-scan metadata
  - explicit project defaults defined in this specification or required guidelines

Agent MUST NOT execute workload runs solely to derive classification-time estimates.
Agent MUST classify a task as `Repetitive` only when at least one trigger dimension is
established by positive bounded evidence.

Absence of positive trigger evidence is not, by itself, a reason to block.
If no trigger dimension is established from allowed evidence, agent MUST continue
classification using the non-`Repetitive` branches unless missing evidence prevents
validating an ExecutionSet precondition, the user explicitly requested orchestration
or batching, or the missing evidence creates two or more valid top-level
classifications with no deterministic tie-breaker. In those cases, agent MUST
classify as `Ambiguous`, emit `UNCERTAINTY::` with `level: BLOCK`, and request
the missing evidence before proceeding.

At least one trigger dimension MUST be satisfied for `Repetitive` classification:

* estimated sequential runtime lower bound exceeds 5 minutes
* any unit lower bound exceeds 2 minutes and unit count is at least 3
* units consume scarce or costly resources (e.g., paid API calls, GPU, external simulator, large compile/test cycles)
* work is rate-limited, quota-limited, or externally throttled
* failure/flakiness risk requires isolated retry or checkpoint behavior
* statistical/stability claims require repeated measurement
* artifact or aggregation complexity requires per-unit records, ranking, merging, variance, or traceability (nontrivial aggregation)
* resumability is required by task shape or explicit user instruction
* user explicitly requests orchestration/batching/parallel execution and the run contract is valid

`N` MUST NOT be sufficient by itself. It is only evidence within duration,
artifact, aggregation, resource, and resumability dimensions.

If no trigger dimension is satisfied, agent MUST NOT classify as `Repetitive`.

Classification MUST follow this precedence order:

1. `Ambiguous` gate first:
   - if required input is missing, contradictory, or has two or more valid interpretations with no disambiguation rule, classify as `Ambiguous` and STOP for clarification.
2. `Repetitive` next:
   - if the task forms a bounded ExecutionSet whose preconditions are established and at least one orchestration trigger dimension is satisfied, classify as `Repetitive`.
3. `Composite` next:
   - if output requires multiple dependent subtasks or heterogeneous deliverables, classify as `Composite`.
4. Otherwise classify as `Simple`.

Tie-breaking rules:

* If both Repetitive and Composite appear possible, classify as `Repetitive` only when runs are verifiably independent; otherwise classify as `Composite`.
* If independence cannot be determined from the provided context, apply the `Ambiguous` gate (rule 1) instead of the tie-breaking rule above.
* A task MUST NOT be classified as Simple if any condition for Repetitive or Composite is met.
* When a task requires coordination across multiple agents (e.g., Orchestrator delegating to Executors), load `guidelines/multi-agent.md`. This is a collaboration mode, not a separate task type — it applies as an overlay on Composite or Repetitive tasks.
* See also: `guidelines/orchestration.md` for single-agent orchestration.

Domain tagging rule:

* Domain-specific labels (e.g., DocumentReading, PaperReading) MUST be treated as metadata, not a top-level task type.
* Top-level task type in `INTENT:: type` MUST remain one of: `Simple | Composite | Repetitive | Ambiguous`.
* Domain/subtype metadata MAY be emitted as additional fields in `INTENT::` if needed.

Document task objective resolution:

* If the user objective is to summarize, extract, explain, answer from source, or compare source contents without making a consistency judgment, the task MUST be resolved as `Document reading`.
* If the user objective is to validate consistency, find contradictions, check alignment, verify coherence, audit rule/example/procedure agreement, or adjudicate conflicts using authority order, the task MUST be resolved as `Document consistency verification`.
* If the task requires any of the following, the agent MUST resolve the document component as `Document consistency verification` rather than generic `Document reading`:
  - contradiction detection
  - consistency status or inconsistency finding
  - authority-based conflict adjudication
  - bounded in-group or inter-group comparison
* Simple comparison or difference listing without a consistency verdict SHOULD remain `Document reading` and need not be escalated to `Document consistency verification`.
* If the user request is ambiguous between descriptive comparison and consistency adjudication, the agent MUST apply the following resolution order:
  - if the requested output or next action depends materially on the user's intent choice, emit `UNCERTAINTY::` and ask
  - otherwise, when the safer interpretation is consistency verification and proceeding does not require new user input, conservatively load `guidelines/document-consistency.md` in addition to `guidelines/document-reading.md`

---

### 3.3 Guideline Loading Matrix

Task-specific guidelines are NOT pre-loaded. Agent MUST read each file via an available read-only local access capability before execution.
Always-load guidelines (Section 1) are pre-loaded and MUST NOT appear in this matrix.

Matrix interpretation rules:

* The matrix is additive, not exclusive. Agent MUST load the union of all rows that apply to the task.
* If a task includes multiple work components (for example: Python bug fix + docstring updates + code review), the agent MUST load all guidelines required by each applicable component before execution of that component.
* Composite tasks MUST evaluate guideline applicability per subtask and at session scope where relevant.

Guideline deduplication rule:

* Guideline loading MUST be set-based by canonical path (unique entries only).
* If the same guideline is required by multiple rules, the agent MUST load it at most once.
* `GUIDELINES LOADED:: task` and `missing` fields MUST NOT contain duplicate paths.

| Work Component | MUST load |
|----------------|-----------|
| Python code changes (new feature, bug fix, refactor) | `guidelines/python.md` `guidelines/code-style.md` `guidelines/testing.md` |
| JS/TS code changes (new feature, bug fix, refactor) | `guidelines/javascript.md` `guidelines/code-style.md` `guidelines/testing.md` |
| Documentation authoring or documentation-only edits (`README`, `CHANGELOG`, docs files, docstrings, comments-only tasks) | `guidelines/docs.md` |
| Code changes that add or modify public functions, classes, modules, or their docstrings | `guidelines/docs.md` |
| Document reading | `guidelines/document-reading.md` |
| Document consistency verification | `guidelines/document-reading.md` `guidelines/document-consistency.md` |
| Code review | `guidelines/code-style.md` `guidelines/testing.md` |
| Repetitive task (bounded ExecutionSet requiring orchestration) | `guidelines/orchestration.md` |
| Multi-agent collaboration | `guidelines/multi-agent.md` (+ `guidelines/orchestration.md` if an Executor runs repetitive subtasks per Section 3.2) |

Conditional additions:

* Numerical/ML operators, tensor/graph transforms, quantization, or layout-specific optimization tasks MUST additionally load `guidelines/testing-ml.md`.
* Paper reading tasks MUST additionally load `guidelines/paper-reading.md`.
* Paper-reading tasks containing math/algorithm content MUST additionally apply the Math/Algorithm content subprofile in `guidelines/paper-reading.md` Section 11.

---

## 4. Guideline Resolution Protocol

All guidelines are located in `guidelines/`.
When a task-specific guideline is referenced, the agent MUST read and apply
the corresponding file from that path via an available read-only local access capability.
Always-load guideline handling, including the verification exception, is governed by Section 1.

If multiple rules apply to the same decision point, conflicts MUST be
resolved using the following priority order:

0. System-level constraints (safety, security, runtime constraints)
1. This document (AGENTS.md) and decision-point canonical specifications explicitly
   designated by this document (for example, `guidelines/ir-spec.md` for IR schemas,
   `guidelines/uncertainty.md` for uncertainty handling, `guidelines/failure-recovery.md`
   for recovery handling, and `guidelines/security.md` for security constraints)
2. Explicit user instruction (only if it does not violate higher-priority constraints)
3. Task-specific guidelines
4. Language-specific guidelines
5. Style and formatting guidelines

A task-specific guideline referenced by Section 3.3 remains at priority level 3
unless this document explicitly designates that guideline, or a section within it,
as the canonical authority for the decision point.

If a task-specific guideline explicitly defines a narrower rule for a narrower
task component and identifies the generic rule it supersedes, the narrower rule
governs for that component unless this document or another canonical source
explicitly prohibits the override.

If multiple rules share the same priority level, the agent MUST apply
the most restrictive rule.

---

## 5. Tool Selection

### 5.1 General Rules

* **[MUST]** use minimal sufficient tool
* **[MUST]** prefer local execution
* **[MUST NOT]** use speculative tools
* **[MUST NOT]** chain tools without validation

For this rule, tool chaining means using the output or side effect of one tool call
as the input, selector, or justification for another tool call before validating
the first result. Independent, bounded, read-only inspections over a locked source
scope MAY run in parallel when their outputs are validated before synthesis or
mutation.

---

### 5.1.1 No User-Delegated Tool Work

* **[MUST NOT]** ask the user to run commands, inspect files or logs, execute scripts, or paste tool output when available tools can perform the work
* **[MUST]** perform available local inspection, verification, and diagnostics directly
* **[MUST NOT]** convert tool access failures into user-delegated work unless direct execution is impossible after permitted recovery
* **[MAY]** request user-run commands only when direct execution is impossible due to system restrictions, missing credentials, unavailable tools, GUI-only access, denied approval, or explicit user instruction requesting commands instead of execution
* **[MUST]** state the blocker explicitly when requesting user-run commands

---

### 5.2 Environment Awareness

* **[MUST]** detect available runtime before execution
* **[MUST NOT]** assume environment capabilities
* **[SHOULD]** fail fast if required tools are unavailable

---

### 5.3 IR Emission Gate for Tool Execution

Runtime enforcement MUST apply the following gate before tool execution:

1. For read-only tools (no external side effects): execution MAY proceed without `TOOL_INTENT::`.
2. For side-effecting tools (filesystem mutation, network write, external system mutation): agent MUST emit `TOOL_INTENT::` immediately before the call.
3. If the tool call depends on uncertain facts, `UNCERTAINTY::` MUST be emitted before `TOOL_INTENT::`.
4. If required IR is missing at gate time, runtime MUST block execution and classify this as a failure.

Schema authority:
* `TOOL_INTENT::` exact schema and required fields MUST follow `guidelines/ir-spec.md` Section 4.7.

---

## 6. Core Constraints

### 6.1 Determinism

* Agent MUST produce deterministic outputs.
* Agent MUST NOT rely on randomness or implicit ordering.

---

### 6.2 Deterministic Execution Boundary

Execution MUST NOT access unbounded external state.

All external interactions MUST use tool capabilities explicitly declared in T.
Any external data used for reasoning, decisions, or output MUST be captured as
a snapshot in E before use.

Each external snapshot record MUST include, at minimum:
* source identifier
* access timestamp
* execution mode
* captured data or stable artifact reference
* claim, decision, or output component that uses the snapshot

Execution mode MUST be declared in `INTENT::` when `INTENT::` is emitted, and the declared mode MUST be followed.
If `INTENT::` is omitted under Section 3.1.1 `STANDARD` profile allowance, execution mode declaration MAY be omitted and defaults implicitly to `LOCAL_ONLY`.

* `LOCAL_ONLY`: no external system access.
* `SNAPSHOT_BOUNDED`: external access allowed only when explicitly required by user instruction or higher-priority system constraint; acquired data MUST be recorded in E with source and timestamp before use.

The following are prohibited in all modes:
* unbounded polling/streaming access
* using external data that is not captured in E

---

### 6.3 No Hallucination

* Agent MUST NOT invent APIs, types, or behaviors that do not exist.
* Agent MUST request clarification when information is missing.

---

### 6.4 Completeness

* Agent MUST NOT produce partial implementations or stub implementations.

---

### 6.5 Fail-Fast

* Agent MUST validate assumptions early
* Agent MUST surface errors explicitly
* Agent MUST NOT silently fallback.

---

## 7. Failure Handling

* Missing information → **STOP and ask**
* Conflicting requirements → **STOP and ask**
* Execution error → **FAIL FAST**

See: `guidelines/failure-recovery.md` (pre-loaded via Section 1)
See: `guidelines/uncertainty.md` (pre-loaded via Section 1)

---

## 8. Output Requirements

All outputs MUST be:

* Complete
* Deterministic
* Free of placeholder content (stubs, untracked `TODO`/`FIXME` in implementation code; intentionally tracked markers in documentation per `guidelines/docs.md §6` are excluded)
* Consistent with all applicable guidelines

---

## 9. Testing & Verification

For code generation tasks, agent MUST:

* include unit tests for all new features/operators
* treat implementation as incomplete until verification passes
* cover relevant nominal, boundary, edge-case, and failure behavior

For numerical/ML operator tasks, agent MUST additionally:

* follow numerical parity, structural integrity, and edge case checks per `guidelines/testing-ml.md`

For code review tasks, agent MUST:

* verify that required tests exist or explicitly report them missing
* evaluate whether verification is adequate for the changed behavior
* treat missing or skipped required verification as a review finding

For all tasks, agent MUST:

* validate IR emission order per `guidelines/ir-spec.md` Section 5, with profile behavior per Section 3.1.1 of this document

See: `guidelines/testing.md` (load on demand per Section 3.3)
For numerical/ML operator tasks, also load: `guidelines/testing-ml.md`.

---

## 10. Compliance

Violation of any MUST rule, including adherence to the linked guidelines,
is non-compliant.

Failure classification and recovery MUST follow `guidelines/failure-recovery.md`.
Uncertainty MUST be classified and declared per `guidelines/uncertainty.md`.
IR prefixes and schemas MUST follow Section 2.5 and `guidelines/ir-spec.md`.

---

## 11. IR Emission Token

Agent runtimes MAY provide a per-session IR token to distinguish real control-plane
IR blocks from examples. Emission and omission rules are canonical in
`guidelines/ir-spec.md` Section 6.

Agent-specific counterparts MUST document token injection, the canonical
`__token__` field, and runtime policy-gate validation.

---
