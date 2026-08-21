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

**Status:** complete

- [x] Deterministic task graph + ready-set resolver
- [x] Scheduler honors `max_agent_concurrency` and `parallelizable`
- [x] Repair policy honors `max_task_repairs`
- [x] Orchestrator model advises only; engine owns state
- [x] Mock task executor (coding agents are Phase 9)

Phase 8 tests run without GPU, model downloads, Switchyard, or internet. Next: Phase 9 coding agents.

## Phase 9 — Coding agents

**Status:** complete

- [x] Logical sessions sharing one coder `ModelClient` (never Switchyard)
- [x] Context assembly from the workspace repo map
- [x] Allowlisted file tools (no unrestricted shell)
- [x] Review loop + repair cap (`max_task_repairs`)
- [x] Expected files and tests are authoritative; reviewer advises

Phase 9 tests run without GPU, model downloads, Switchyard, or internet. Next: Phase 10 hardware and runtime.

## Phase 10 — Hardware and runtime

**Status:** complete

- [x] `HardwareProvider` + CPU / NVIDIA-smi / mock adapters
- [x] `ContainerRuntime` + Podman adapter (no `--privileged`)
- [x] Dual-GPU role mapping remains profile YAML
- [x] Doctor + System health show detection; concurrency is recommended, not auto-raised

Phase 10 tests run without GPU, model downloads, Switchyard, or internet. Next: Phase 11 complete UI.

## Phase 11 — Complete UI

**Status:** complete

- [x] Job detail page with pipeline, pause/resume/cancel, SSE events
- [x] Settings shows network and runtime policy
- [x] Reports write `BREACH_REPORT.md` (no chain-of-thought)
- [x] Dashboard, New Work, Models, System remain operator-facing

Phase 11 tests run without GPU, model downloads, Switchyard, or internet. Next: Phase 12 end-to-end validation.

## Phase 12 — End-to-end validation

**Status:** complete

- [x] CPU mock golden path through API (`GET /health` → `{"status":"ok"}`)
- [x] single-GPU and dual-GPU profile YAML tests (mapping is configuration)
- [x] PromptPiper and Switchyard mock HTTP through the API
- [x] Containerfile/compose static checks (`privileged: false`; live image build opt-in)

Phase 12 tests run without GPU, model downloads, Switchyard, internet, or Podman image builds. Set `BREACH_BUILD_CONTAINERS=1` to run live `podman build`.
