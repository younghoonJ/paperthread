> Confidential & Proprietary | Author: Younghoon | © 2026 Younghoon | AGENTS.md suite internal use only | Updated: 2026-05-11 (positive-evidence trigger alignment)

---

# Orchestration & Repetitive Tasks Specification

---

This document covers single-agent orchestration only.
For inter-agent collaboration, refer to: `guidelines/multi-agent.md`.

## 0. Abstract

Defines deterministic execution rules for bounded ExecutionSets: classification
triggers, run contracts, WorkerSlot planning, checkpointing, artifact logging,
failure recovery, aggregation, and orchestration-specific IR.

Orchestration is not "many jobs." Orchestration is required when a bounded set
of execution units needs explicit execution management to be correct, efficient,
auditable, or recoverable.

## 1. Scope

This document applies when a task is classified as `Repetitive` under
`AGENTS.md` Section 3.2.

It applies to:

* benchmarks
* A/B tests
* repeated test execution
* ML experiments
* cost/resource-bound API batches
* independent shards requiring deterministic aggregation
* resumable long-running local workloads

This document does not apply to:

* dependent multi-step workflows that should be `Composite`
* multi-agent delegation, which is governed by `guidelines/multi-agent.md`
* unbounded polling or streaming workloads
* workloads without a finite unit set or finite stopping rule
* unsafe workloads whose side effects cannot be isolated

---

## 2. Terminology

* **ExecutionSet**: A bounded set of execution units that share one run contract.
* **ExecutionUnit**: One independently executable or explicitly partitionable unit.
* **RunContract**: The declared contract for unit inputs, outputs, validation,
  side effects, artifacts, retry policy, and aggregation.
* **WorkerSlot**: An internal execution slot inside one agent session. A WorkerSlot
  is not a multi-agent Executor.
* **Orchestrator Loop**: The single-agent control flow that plans, dispatches,
  validates, checkpoints, recovers, and aggregates ExecutionUnits.
* **Checkpoint**: A validation gate that records progress, integrity, failure
  status, budget/quota status, and the next decision.
* **RunRecord**: A per-unit or per-attempt artifact used for audit and resume.
* **Aggregation**: Deterministic construction of the final result from validated
  RunRecords.

---

## 3. Orchestration Trigger

### 3.1 Required Preconditions

Orchestration MUST be used only when all ExecutionSet preconditions are satisfied:

* **[MUST]** A finite unit set or finite stopping rule is known.
* **[MUST]** A classification RunContract is established with unit input,
  expected output, validation rule, side-effect boundary, artifact policy, and
  aggregation key.
* **[MUST]** Units are independent or partitionable with explicit dependencies.
* **[MUST]** Aggregation is deterministic.
* **[MUST]** Per-unit progress has meaningful recoverability value.

If any precondition is missing, contradictory, or materially uncertain, the agent
MUST classify the task as `Ambiguous`, emit `UNCERTAINTY::` with `level: BLOCK`,
and request the missing information.

If unit dependencies require serial reasoning or shared mutable state, the task
MUST be classified as `Composite`, not `Repetitive`.

### 3.2 Trigger Dimensions

After the preconditions are satisfied, orchestration MUST be used when positive
bounded evidence establishes at least one trigger dimension:

| Dimension | Trigger condition |
|---|---|
| `DURATION` | Estimated sequential runtime lower bound exceeds 5 minutes. |
| `LONG_UNIT` | Any unit lower bound exceeds 2 minutes and unit count is at least 3. |
| `COST_RESOURCE` | Units consume scarce/costly resources such as paid API calls, GPU, external simulator time, or large compile/test cycles. |
| `EXTERNAL_QUOTA` | Units are rate-limited, quota-limited, or externally throttled. |
| `FAILURE_RISK` | Bounded evidence indicates flaky, failure-prone, or nondeterministic runs requiring isolated retry or checkpoint behavior. |
| `STATISTICAL_STABILITY` | The requested result depends on repeated measurement, variance, confidence, pass-rate, or best-of-N selection. |
| `ARTIFACT_AGGREGATION` | Correct output requires per-unit records, ranking, merging, variance, traceability, or nontrivial aggregation. |
| `RESUMABILITY` | The task shape or user instruction requires resumable progress. |
| `USER_REQUEST` | User explicitly requests orchestration, batching, parallel execution, a run matrix, or resumable execution, and the RunContract is valid. |

`N` MUST NOT be sufficient by itself. Unit count is only evidence inside the
duration, artifact, aggregation, resource, and resumability dimensions.

### 3.3 Bounded Evidence

Trigger analysis MUST use bounded evidence only. Evidence priority:

1. user-provided runtime, cost, SLA, quota, failure-rate, or resumability requirement
2. local historical run metadata/logs for an equivalent RunContract
3. repository metadata, test configuration, benchmark configuration, or experiment matrix
4. bounded read-only pre-scan metadata
5. explicit project defaults defined in `AGENTS.md` or required guidelines

The agent MUST NOT execute workload runs solely to derive classification-time
estimates.

The agent MUST classify a task as `Repetitive` only when at least one trigger
dimension is established by positive bounded evidence.

Absence of positive trigger evidence is not, by itself, a reason to block.
If no trigger dimension is established from allowed evidence, the agent MUST
continue classification using the non-`Repetitive` branches unless missing
evidence prevents validating an ExecutionSet precondition, the user explicitly
requested orchestration or batching, or the missing evidence creates two or more
valid top-level classifications with no deterministic tie-breaker. In those
cases, the agent MUST classify as `Ambiguous`, emit `UNCERTAINTY::` with
`level: BLOCK`, and request the missing evidence before proceeding.

### 3.4 Non-Trigger Rule

The agent MUST NOT use orchestration when all of the following are true:

* unit count is 3 or fewer
* estimated total sequential upper bound is under 3 minutes
* user did not explicitly request orchestration, batching, parallel execution,
  a run matrix, or resumable execution
* no external quota or costly resource is involved
* no statistical/stability claim is requested
* no resumability requirement exists
* aggregation is trivial
* isolated unit recovery is unnecessary

The agent MUST NOT use orchestration when side effects cannot be isolated or the
classification RunContract cannot be established.

---

## 4. Entry and IR Requirements

Before dispatch, the agent MUST emit:

1. `INTENT::` with `type: Repetitive`
2. `GUIDELINES LOADED::` including `guidelines/orchestration.md`
3. `PLAN::` with `type: Repetitive`
4. `ORCHESTRATION_PLAN::`

During execution, the agent MUST emit:

* `TOOL_INTENT::` immediately before every side-effecting tool call
* `UNCERTAINTY::` before acting on uncertain elements
* `FAILURE::` immediately on execution failure detection
* `ORCHESTRATION_CHECKPOINT::` at every required checkpoint
* `EXECUTION_STATE::` when interrupted, escalated, completed, or otherwise required
* `ORCHESTRATION_SUMMARY::` before final output

Schema authority: `guidelines/ir-spec.md`.

Recommended sequence:

```text
INTENT:: -> GUIDELINES LOADED:: -> PLAN:: -> ORCHESTRATION_PLAN::
-> ORCHESTRATION_CHECKPOINT::* -> ORCHESTRATION_SUMMARY:: -> final output
```

`TOOL_INTENT::`, `UNCERTAINTY::`, `FAILURE::`, and `EXECUTION_STATE::` are inserted
at their required points.

---

## 5. RunContract

Before `Repetitive` classification, the agent MUST establish the classification
RunContract required by Section 3.1.

Before dispatch, the Orchestrator Loop MUST expand that classification
RunContract into a dispatch RunContract with:

* stable `run_contract_id`
* unit input schema or source-reference schema
* expected per-unit output schema
* validation success criteria
* validation failure criteria
* artifact policy
* side-effect boundary
* retry policy
* deterministic aggregation method
* ordering key for aggregation

When materially relevant, the RunContract MUST also include:

* runtime lower/upper estimates
* cost or quota limits
* environment snapshot requirements
* baseline or golden reference
* statistical reporting requirements
* partial-success rules

The dispatch RunContract MAY be summarized in chat, but the artifact record MUST
contain enough detail to resume or audit the run.

---

## 6. Unit Inventory

Before dispatch, the agent MUST build a deterministic Unit Inventory.

Each ExecutionUnit MUST have:

* `unit_id`
* input summary or source reference
* dependency list, usually empty
* validation target
* side-effect scope
* artifact path

When available, each unit SHOULD also include:

* estimated runtime
* estimated cost
* resource class
* retry eligibility

Unit ordering MUST be deterministic:

1. explicit user order
2. stable source order
3. lexical order
4. numeric order

If none applies, the agent MUST emit `UNCERTAINTY:: BLOCK` instead of inventing
an ordering.

---

## 7. WorkerSlot Planning

WorkerSlots are internal execution slots. They MUST NOT be treated as multi-agent
Executors.

The agent MUST compute WorkerSlot count using bounded caps:

```text
workers = min(
  unit_count,
  policy_max_workers,
  runtime_cap,
  quota_cap,
  resource_cap,
  isolation_cap
)
```

Definitions:

* `policy_max_workers` defaults to 8 unless a stricter local rule applies.
* `runtime_cap` is the largest useful concurrency from runtime estimates.
* `quota_cap` is the largest safe concurrency from rate limits or quotas.
* `resource_cap` is the largest safe concurrency from CPU/GPU/memory/process constraints.
* `isolation_cap` is 1 when side effects cannot be safely parallelized.

If a safe cap cannot be established and concurrency materially affects correctness
or safety, the agent MUST emit `UNCERTAINTY:: BLOCK`.

If concurrency is unsafe but the ExecutionSet otherwise requires orchestration,
the agent MAY use `workers = 1` with checkpointed sequential execution.

---

## 8. Partitioning

The agent MUST declare the partition strategy before dispatch and MUST NOT change
it mid-run unless a checkpointed re-plan is emitted.

Allowed strategies:

* `MODULO`: use when unit costs are unknown or approximately equal.
* `ESTIMATED_LOAD`: use when per-unit cost estimates are available.
* `SEQUENTIAL_CHECKPOINTED`: use when parallelism is unsafe but orchestration is
  needed for checkpointing, artifacts, retry, or aggregation.

Modulo partitioning:

```text
slot_index = stable_unit_index mod workers
```

Estimated-load partitioning:

```text
sort units by (-estimated_cost, unit_id)
assign each unit to the currently lightest slot, tie-breaking by slot_id
```

---

## 9. Checkpoints

### 9.1 Required Checkpoints

The agent MUST execute the following checkpoints when orchestration is active:

| Checkpoint | Required when | Purpose |
|---|---|---|
| `PREFLIGHT` | Always | Validate RunContract, Unit Inventory, artifacts, side-effect boundaries, and runtime availability. |
| `SMOKE` | Unknown failure risk, costly runs, external systems, new RunContract, or high-impact output | Test the smallest safe sample before full dispatch. |
| `EARLY` | Unit count is at least 5 or estimated total lower bound exceeds 5 minutes | Detect systemic failure before large waste. |
| `HALF` | Unit count is at least 2, or the RunContract declares an intra-unit progress metric | Preserve the existing 50% progress invariant when progress can be measured deterministically. |
| `BUDGET` | Costly, quota-bound, or long-running work | Stop before budget/quota exhaustion. |
| `TERMINAL` | Always | Validate aggregation, artifact integrity, and final report coverage. |

The 50% checkpoint MUST NOT be the first validation checkpoint for costly,
quota-bound, external, flaky, or high-impact workloads.

For an atomic single-unit ExecutionSet without a declared intra-unit progress
metric, the agent MUST omit `HALF` from the checkpoint policy and record the
basis in `ORCHESTRATION_PLAN:: trigger_analysis.basis`.

### 9.2 Stop Conditions

The agent MUST stop or re-plan when any stop condition is met:

* RunContract validation fails.
* Unit Inventory is incomplete or non-deterministic.
* Same failure signature appears in two independent units.
* Failure rate exceeds the declared threshold after minimum sample size.
* Artifact integrity check fails.
* Budget or quota reaches the declared stop threshold.
* No progress can be recorded for a bounded interval.
* Aggregation cannot be computed from completed records.
* Side-effect boundary is violated.

The decision at each checkpoint MUST be one of:

* `CONTINUE`
* `STOP`
* `REPLAN`
* `ESCALATE`

---

## 10. Artifact Logging

Artifacts MUST be stored under a workspace-scoped path:

```
artifacts/orchestration/YYYY-MM-DD_<task_slug>/
```

Absolute fixed roots MUST NOT be required.

Recommended artifact structure:

```text
artifacts/orchestration/YYYY-MM-DD_<task_slug>/
  manifest.json
  run_contract.json
  units.jsonl
  attempts.jsonl
  checkpoints.jsonl
  results.jsonl
  summary.json
  logs/
  outputs/
```

Each attempt record MUST include:

* `unit_id`
* `attempt`
* `status` (`COMPLETE | FAILED | BLOCKED | SKIPPED`)
* `started_at`
* `ended_at`
* `input_ref`
* `output_ref`
* `validation_status` (`PASS | FAIL | NOT_RUN`)
* `failure_type`
* `failure_signature`
* `retryable`
* `environment_snapshot_ref`
* `side_effects_ref`

Each run, attempt, failure, blocked unit, skipped unit, checkpoint, and aggregation
decision MUST be logged.

The agent MUST NOT cherry-pick successful results.

---

## 11. Failure Handling

### 11.1 Failure Types

Each orchestration failure MUST be classified as exactly one:

* `UNIT_FAILURE`: one unit fails without invalidating the RunContract.
* `SYSTEMIC_FAILURE`: multiple units fail with the same failure signature.
* `CONTRACT_FAILURE`: output schema, validation rule, side-effect boundary, or aggregation contract is wrong.
* `ENVIRONMENT_FAILURE`: runtime, dependency, resource, or external service is unavailable.
* `QUOTA_FAILURE`: rate limit, budget, or usage cap is reached.
* `ARTIFACT_FAILURE`: required artifacts cannot be written, read, or validated.
* `AGGREGATION_FAILURE`: completed records cannot produce the requested result.

### 11.2 Mapping to FAILURE:: IR Types

When emitting `FAILURE::` (schema per `guidelines/ir-spec.md` Section 4.4), the `type`
field MUST use `Type1 | Type2 | Type3` from `guidelines/failure-recovery.md`.
Map orchestration failure types as follows:

| Orchestration Failure Type | `FAILURE:: type` | Rationale |
|---|---|---|
| `UNIT_FAILURE` | `Type2` | Execution proceeded but produced incorrect or incomplete output. |
| `SYSTEMIC_FAILURE` | `Type2` (use `Type3` if the failure pattern went undetected until self-audit) | Multiple execution faults; `Type3` when no explicit error signal was present. |
| `CONTRACT_FAILURE` | `Type1` | RunContract specification is missing, contradictory, or underspecified. |
| `ENVIRONMENT_FAILURE` | `Type2` | Execution halted due to runtime, dependency, or external service unavailability. |
| `QUOTA_FAILURE` | `Type2` | Execution halted by resource, rate limit, or budget exhaustion. |
| `ARTIFACT_FAILURE` | `Type2` | Artifact write, read, or validation operation failed during execution. |
| `AGGREGATION_FAILURE` | `Type2` | Validated RunRecords could not produce the requested aggregate result. |

When `CONTRACT_FAILURE` is discovered before execution begins, it MUST be classified
as `Type1`. When discovered mid-run, classify as `Type2`.

### 11.3 Retry Policy

Retries MUST follow the RunContract.

The agent MUST:

* retry only failures declared retryable
* keep unit inputs unchanged during retry
* record every attempt
* cap retries per unit and globally
* record a new environment snapshot if retry changes the environment

The agent MUST NOT retry deterministic validation failures unless the RunContract
is revised through an explicit re-plan.

### 11.4 Partial Success

Partial success MAY be delivered only when all are true:

* completed units are independently valid
* missing, failed, skipped, and blocked units are identified
* aggregation method supports partial data
* final output states coverage and residual risk
* user objective can still be satisfied

Otherwise, the agent MUST stop and escalate or report a resumable blocked state.

---

## 12. Aggregation and Completion

The agent MUST aggregate only validated RunRecords.

Aggregation MUST:

* use the ordering key declared in the RunContract
* preserve failed, skipped, and blocked unit identities
* report partial coverage when applicable
* include variance, pass-rate, confidence, or best-of-N details when requested
* compare against baseline when a baseline is part of the RunContract
* validate final artifact integrity before final output

The terminal summary MUST be emitted as `ORCHESTRATION_SUMMARY::` per
`guidelines/ir-spec.md` Section 4.7.3 and MUST include all minimum schema fields:

* `run_contract_id`
* `total_units`
* `completed_units`
* `failed_units`
* `blocked_units`
* `skipped_units`
* `aggregation_status`
* `artifact_root`
* `final_status`

In addition, the final prose output MUST include a **residual risks** section
identifying incomplete, failed, skipped, or blocked units and their operational impact.

---

## 13. Runtime Detection

The agent MUST detect only runtime capabilities required by the RunContract.

The agent MUST NOT:

* assume runtime tools exist
* hardcode a universal command set
* perform workload runs solely for classification
* bypass sandbox, approval, or security boundaries

Runtime checks must be minimal, bounded, and relevant to the declared execution
boundary.

---

## 14. Security and Isolation

The agent MUST:

* isolate side effects by unit or force `workers = 1`
* avoid production data unless explicitly authorized
* constrain side effects to the RunContract boundary
* record external snapshots before use under `SNAPSHOT_BOUNDED`
* prevent cross-unit leakage through shared mutable state

The agent MUST NOT orchestrate unsafe parallel side effects.

---

## 15. Prohibitions

The agent MUST NOT:

* use unit count alone as an orchestration trigger
* bypass required IR emissions
* dispatch units before RunContract validation
* skip required checkpoints
* mutate partitioning logic mid-run without re-plan
* reinterpret WorkerSlots as multi-agent Executors
* continue after a stop condition without `ORCHESTRATION_CHECKPOINT::`
* aggregate unvalidated or cherry-picked records
* hide failed, skipped, or blocked units from final output

---

## 16. Compliance

Per AGENTS.md Section 10 and the runtime-local counterpart.

---

## 17. Integration with AGENTS.md

This document extends:

* **Section 3.2**: `Repetitive` classification uses the ExecutionSet gate.
* **Section 5.3**: `TOOL_INTENT::` is required before side-effecting tool calls.
* **Section 6.1**: partitioning and aggregation must be deterministic.
* **Section 7**: failure recovery follows this document and `guidelines/failure-recovery.md`.
* **Section 9**: verification includes checkpoint, artifact, and aggregation validation.

`AGENTS.md` Section 4 (Guideline Resolution Protocol) applies.
In conflict, `AGENTS.md` takes precedence.

---

## Appendix A. Non-Normative Trigger Examples

| Scenario | Classification |
|---|---|
| 100 pure string transforms, total under 30 seconds, trivial aggregation | Not Repetitive unless user explicitly requests safe batching. |
| 4 independent GPU experiments, 20 minutes each | Repetitive due `LONG_UNIT`, `COST_RESOURCE`, and `RESUMABILITY`. |
| 8 repeated tests to estimate pass rate | Repetitive due `STATISTICAL_STABILITY`. |
| 6 API simulations under a strict rate limit | Repetitive due `EXTERNAL_QUOTA`. |
| 12 dependent steps where each consumes previous output | Composite, not Repetitive. |
| 10 jobs mutating the same unsafe resource | Ambiguous or blocked until isolation is declared. |


---
