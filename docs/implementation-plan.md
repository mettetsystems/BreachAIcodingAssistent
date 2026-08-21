# BreachSDE Implementation Plan

Work one module at a time. Do not start the next module while tests fail. Stop after each phase and report results.

## Phase 0 — Repository audit

**Status:** complete

Inspected this repository (greenfield: spec + Cursor rules only), PromptPiperCode ingest contracts, and local Switchyard availability (not installed).

Delivered:

- [docs/architecture.md](architecture.md)
- [docs/module-map.md](module-map.md)
- this file

## Phase 1 — Portable foundation

**Status:** complete

- [x] `breach-domain`
- [x] `breach-config` + filesystem path adapter
- [x] `breach` CLI and thin wrappers
- [x] FastAPI health API
- [x] basic React/Vite frontend
- [x] Podman Containerfiles + compose + runtime profiles
- [x] lint, typecheck, unit tests, frontend build/tests

Phase 1 tests run without GPU, model downloads, Switchyard, or PromptPiper. Next: Phase 2 persistence and state machine.

## Phase 2 — Persistence and state machine

**Status:** complete

- [x] `breach-storage` ports, memory mocks, `JobService`
- [x] `breach-events` audit helpers
- [x] SQLite WAL adapter (`adapters/sqlite`)
- [x] persisted job state + recovery of in-flight jobs
- [x] thin job API + health storage status
- [x] lint, typecheck, tests (mock + SQLite)

Next: Phase 3 prompt ingestion.

## Phase 3 — Prompt ingestion

**Status:** complete

- [x] `PromptSource` protocol and `coding_prompt_spec` models
- [x] `ManualPromptSource`, `LocalArtifactSource`, `MockPromptSource`
- [x] `PromptPiperSource` HTTP adapter (no shared database)
- [x] persist imported prompts; `CREATED` → `PROMPT_IMPORTED`
- [x] prompt API + New Work UI
- [x] tests without PromptPiperCode, GPU, or internet

Phase 3 tests run without GPU, model downloads, Switchyard, or a live PromptPiper server. Next: Phase 4 model abstraction.

## Phase 4 — Model abstraction

**Status:** complete

- [x] `ModelClient` protocol, `ModelRequest` / `ModelResponse`
- [x] `MockModelClient` and role registry
- [x] OpenAI-compatible HTTP adapter (llama.cpp/vLLM speak this protocol)
- [x] endpoint health probes without live GPU/models in tests
- [x] `/models` API + Models page

Phase 4 tests run without GPU, model downloads, Switchyard, or internet. Next: Phase 5 planning.

## Phase 5 — Planning

**Status:** complete

- [x] `PlanningRouter`, `PlanningRequest`, `PlanningResult`
- [x] `MockPlanningRouter` golden-path `ExecutionPlan`
- [x] `LocalPlanningRouter` via planner `ModelClient`
- [x] Hybrid router + Switchyard HTTP adapter (no SDK types in domain)
- [x] `PROMPT_IMPORTED` → `VALIDATED` → `PLANNING` → `PLAN_CREATED`
- [x] no silent foundation escalation when `local_only`

Phase 5 tests run without GPU, model downloads, Switchyard, or internet. Next: Phase 6 workspace.

## Phase 6 — Workspace

**Status:** complete

- [x] Isolated job layout under `Documents/BreachSDE/jobs/{job_id}/`
- [x] `Path.is_relative_to` path safety (including symlink escape)
- [x] File tools scoped to `project/`
- [x] Snapshots of `project/`
- [x] Filesystem repository map (no vector DB, no Tree-sitter dependency)

Phase 6 tests run without GPU, model downloads, Switchyard, or internet. Next: Phase 7 execution.

## Phase 7 — Execution

**Status:** complete

- [x] Allowlisted host command runner (no shell, cwd = project)
- [x] Timeouts and sanitized environment
- [x] Network policy (coding/testing disabled by default; `local_only` forces off)
- [x] `run_tests` / `read_test_result` + `apply_patch`
- [x] Audit events for commands, tests, denials

Phase 7 tests run without GPU, model downloads, Switchyard, or internet. Next: Phase 8 orchestration.

## Phase 8 — Orchestration

Task graph, dependency resolver, scheduler, orchestrator-model advice, retry policy. LLM ≠ workflow engine.

## Phase 9 — Coding agents

Sessions sharing one coder endpoint, context assembly, tools, repair loop (max 3), review loop.

## Phase 10 — Hardware and runtime

Hardware providers, Podman runtime adapter, profiles, dual-GPU mapping as configuration.

## Phase 11 — Complete UI

Dashboard, prompt selection, job page (SSE), models, system, settings, reports.

## Phase 12 — End-to-end validation

CPU mock golden path, single-GPU and dual-GPU config tests, PromptPiper and Switchyard mocks, container builds, full test suite.

Golden path request: FastAPI app with `GET /health` returning `{"status":"ok"}`, pytest, README.
