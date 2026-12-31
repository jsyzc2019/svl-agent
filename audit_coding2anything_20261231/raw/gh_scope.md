# Scope and classification

Code2Anything studies how model-generated programs produce artifacts, environments, or behavior. This repository follows the current [survey scope](https://arxiv.org/html/2612.11844v1#S2.SS7) and [application chapters](https://arxiv.org/html/2612.11844v1#S5). Scope decisions remain open to revision as the team checks the evidence.

## Inclusion test

A core **method** must satisfy all three conditions:

1. **C1 — Executable representation:** a model writes or revises code, markup, a DSL, a construction sequence, a reward function, or another representation with identifiable execution semantics.
2. **C2 — Observable result:** an executor produces a test outcome, rendered artifact, environment transition, application state change, or physical behavior.
3. **C3 — Execution matters:** evaluation, training, or system design uses the executed result, beyond matching program text.

Execution can be deterministic, stochastic, simulated, or physical. Iterative feedback is optional; a one-pass method can qualify.

## Organize by application domain

Assign one primary domain and cross-reference other domains when needed:

1. Software engineering.
2. Web applications and software operation.
3. Documents, design, and data expression.
4. Audio and video.
5. CAD and 3D design.
6. Games, embodiment, and simulation.
7. Research Software and Scientific Workflows.

Domains overlap. Assign the primary domain by the task and evaluated outcome, and count each work once.

CAD and 3D design currently focuses on scene reconstruction, parametric geometry, and construction programs. Research Software and Scientific Workflows focuses on computational implementation, experiment execution, and research reproduction. These names describe the evidence covered by the manuscript rather than promising coverage of every engineering or scientific activity.

The three **outcome roles** are complementary annotations: **artifact** creation/editing, **environment** construction, and **action** execution/control. A work may have several roles; these roles do not replace the domain structure.

## Boundary decisions

| Case | Treatment |
| --- | --- |
| Repository patches; inverse tasks such as screenshot-to-HTML | Core when C1–C3 hold; evaluation must use the executed or rendered result. |
| CAD command sequences; hybrid code-plus-generator pipelines | Eligible under C1–C3. General-purpose language models are not required; focus on the program-mediated component. |
| Robot code or structured skill programs | Eligible under C1–C3. Text-serialized poses or motor commands alone do not establish a program. |
| Shell, API, or MCP operation sequences | Eligible when the generated representation has executable semantics and satisfies C1–C3. |
| Pure GUI actions; direct pixel, mesh, waveform, or action generation | Context when no generated executable intermediate exists. A code-based verifier alone does not satisfy C1. |
| WorldDraft's draft-to-video evaluation | Context benchmark for the downstream rendering stage. It checks whether video generators preserve program-defined dynamics and requested appearance; it does not evaluate coding-agent construction of those programs. |
| PoT/PAL-style reasoning used only to obtain a text answer | Context, rather than a core artifact, environment, or behavior task. |
| Classical synthesis and isolated function completion | Background/context under the current editorial scope, even when execution-based tests exist. |

## Keep three decisions separate

- **Resource type:** `method`, `benchmark`, `tool`, `dataset`, or `survey` describes what the entry contributes.
- **`core_or_context`:** `core` directly addresses the central scope; `context` provides background, a neighboring approach, or a boundary comparison. For benchmarks, datasets, and tools, assess the workflows they evaluate or support; do not treat the resource itself as a program-generation method. State the reason for ambiguous cases.
- **`evidence_level`:** records what was actually checked, using the [evidence policy](evidence-policy.md). Neither a core label nor a publication venue establishes full-text verification.

Keep unresolved scope proposals in the review discussion until they can be assigned a justified `core` or `context` label.
