# BreachSDE Module Map

Status values: **done**, **planned**. Empty packages are not created until they have real code.

| Module | Responsibility | Public interface | Dependencies | Adapters | Tests | Status |
|---|---|---|---|---|---|---|
| `breach-domain` | Core types, plan contract, job state transitions | `Job`, `ExecutionPlan`, `ExecutionTask`, `JobStatus`, `ModelRole`, `JobStateMachine` | Pydantic only | none | unit + architecture import guards | **done** |
| `breach-config` | Typed settings, profiles, model endpoints, limits, network policy | `AppConfig`, `PathProvider`, `load_app_config` | domain, pydantic-settings, PyYAML | consumes filesystem `PathProvider` | unit + `MockPathProvider` | **done** |
| `adapters/filesystem` | OS-aware Documents directory and data-root paths | `PlatformPathProvider` | config protocol, platformdirs | itself | unit with mocked documents dir | **done** |
| `breach-cli` | Cross-platform `breach` commands | `breach doctor\|build\|test\|run\|stop\|status\|models\|config` | config, filesystem | subprocess for tools/Podman | unit for repo discovery, doctor, config dump | **done** |
| `apps/api` | Health + jobs + prompts + models + planning + workspace + execute + orchestrate + agents + hardware + settings + reports | `/health`, `/jobs`, `/prompts`, `/models`, `/hardware`, `/config`, workspace, execute, orchestrate, agents, SSE events, reports | FastAPI, config, storage, prompts, models, planning, workspace, context, execution, orchestration, agents, hardware, reporting | PromptPiper, OpenAI-compatible, Switchyard HTTP, SQLite, nvidia-smi, Podman | TestClient + mocks | **done** (Phase 11) |
| `apps/web` | Operator shell | Dashboard, New Work, Jobs, Models, System, Settings, Reports | React, Vite | HTTP + SSE to API | vitest, eslint, tsc | **done** (Phase 11) |
| `infra/containers` + `infra/compose` | OCI images and compose for api/web | Containerfiles, `compose.yaml` | none in domain | Podman at the edge | static unprivileged checks; live build opt-in | **done** (Phase 12) |
| `infra/profiles` | Runtime profile data | `cpu`, `single-gpu`, `dual-nvidia`, `external-endpoints` YAML | none | none | loaded by config tests | **done** |
| `breach-prompts` | Prompt ingest | `PromptSource`, `ImportedPrompt`, `CodingPromptSpec` | domain | manual, local artifact, PromptPiper HTTP | unit + mock HTTP | **done** (Phase 3) |
| `breach-models` | Normalized generation | `ModelClient`, `ModelRegistry`, `MockModelClient` | domain | OpenAI-compatible HTTP, mock | unit + mock HTTP | **done** (Phase 4) |
| `breach-planning` | Validated `ExecutionPlan` | `PlanningRouter`, `MockPlanningRouter`, `LocalPlanningRouter`, `HybridPlanningRouter` | domain, models, prompts, storage | Switchyard HTTP | unit + mock HTTP | **done** (Phase 5) |
| `breach-storage` | Persistence ports, job state service, recovery | `JobRepository`, `EventRepository`, `ConfigurationRepository`, `JobService` | domain, events | memory mock | unit + interface tests | **done** (Phase 2) |
| `breach-events` | First-class audit events | `audit_event_for_transition`, recovery events | domain | consumed by `JobService` | unit | **done** (Phase 2) |
| `breach-workspace` | Isolated job directories + path safety | `WorkspaceService`, file tools, snapshots | domain | pathlib/shutil | unit (escape + snapshot) | **done** (Phase 6) |
| `breach-context` | Repo map, text search, python symbols | `RepoMapper`, `FilesystemTextSearcher` | domain | filesystem walk (no vector DB) | unit | **done** (Phase 6) |
| `breach-execution` | Audited tools, command runner, tests | `CommandRunner`, `ExecutionService`, `apply_patch` | domain, workspace, storage | host runner | unit + timeout/policy | **done** (Phase 7) |
| `breach-orchestration` | Deterministic task graph + repair limits | `TaskGraph`, `Scheduler`, `Orchestrator`, `OrchestratorAdvisor` | domain, storage, workspace, models | mock executor (agents later) | unit + golden-path API | **done** (Phase 8) |
| `breach-agents` | Logical coding sessions sharing one coder endpoint | `AgentPool`, `CodingAgentExecutor`, context + tools | domain, models, context, workspace, execution, storage, orchestration port | mock/golden coder | unit + golden files | **done** (Phase 9) |
| `breach-hardware` | Detect CPU/RAM/GPU/runtime | `HardwareProvider`, `HardwareProfile`, `ContainerRuntime` | domain | CPU + mock; NVIDIA-smi adapter | unit + mocked nvidia-smi | **done** (Phase 10) |
| `adapters/nvidia` | nvidia-smi GPU inventory | `NvidiaHardwareProvider` | hardware port | subprocess `nvidia-smi` (no CUDA SDK) | mocked CSV | **done** (Phase 10) |
| `adapters/podman` | Container engine | `PodmanRuntime` | hardware `ContainerRuntime` | Podman CLI | mock + privileged-denied | **done** (Phase 10) |
| `adapters/sqlite` | Default store | SQLite WAL repositories | storage + prompts ports | stdlib `sqlite3` | unit + WAL/recovery | **done** (Phase 2–3) |
| `adapters/promptpiper` | PromptPiperCode HTTP | `PromptPiperSource` | prompts port | httpx (no shared DB) | MockTransport | **done** (Phase 3) |
| `adapters/switchyard` | Hybrid planning classify/plan HTTP | `SwitchyardClassifier`, `SwitchyardFoundationPlanner` | planning port | httpx (no Switchyard SDK) | MockTransport | **done** (Phase 5) |
| `adapters/openai_compatible` | Local OpenAI-compatible HTTP | `OpenAICompatibleClient` | models port | httpx (`/v1/chat/completions`, `/v1/models`) | MockTransport | **done** (Phase 4) |
| `breach-reporting` | `BREACH_REPORT.md` and JSON artifacts | report builders | domain, events, workspace | filesystem | unit | **done** (Phase 11) |

## PromptPiperCode contract

Ingest via `PromptSource`. Do not share PromptPiperCode's database.

- Machine-readable: `coding_prompt_spec.json`
- Human-readable: `optimized_prompt.md`
- HTTP: `GET /registry/prompts`, `GET /registry/prompts/{id}`, `GET /registry/prompts/{id}/artifacts/{filename}`

## Switchyard

Hybrid planning only. Adapter HTTP contract: `POST /v1/classify`, `POST /v1/plan`, `GET /health`. Switchyard SDK types must not enter the domain. `local_only` forbids a foundation route.
