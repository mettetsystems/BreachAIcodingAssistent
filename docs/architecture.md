# BreachSDE Architecture

BreachSDE is a local-first software development environment. AI models plan and write code; deterministic software owns workflow, isolation, and completion.

The desired result is a portable platform whose models, routing, hardware, container runtime, storage, prompt source, and infrastructure can change independently.

## Portable core, replaceable edges

```text
                  ┌──────────────────────┐
                  │      BreachSDE       │
                  │    Portable Core     │
                  └──────────┬───────────┘
                             │
             ┌───────────────┼───────────────┐
             │               │               │
             ▼               ▼               ▼
        Planning Port   Model Port      Storage Port
             │               │               │
        ┌────┴────┐     ┌────┴────┐     ┌────┴────┐
        │         │     │         │     │         │
   Switchyard   Local llama.cpp  vLLM SQLite   Filesystem

             ┌───────────────┼───────────────┐
             │               │               │
             ▼               ▼               ▼
        Runtime Port    Hardware Port    Prompt Port
             │               │               │
         Podman/Host    NVIDIA/CPU     PromptPiper/File
```

The domain core MUST NOT depend on Fedora, Windows, macOS, Podman, NVIDIA, CUDA, llama.cpp, vLLM, NeMo Switchyard, PromptPiperCode, GitHub, OpenAI, Anthropic, a specific model, or a specific database.

Infrastructure belongs behind protocols and adapters.

## Dependency direction

Dependencies flow toward the domain.

```text
Adapter  →  Port/Protocol  →  Domain
```

Correct: SQLite adapter implements `JobRepository`; domain never imports SQLAlchemy.

Incorrect: domain imports FastAPI, Podman, or a provider SDK.

Phase 1 enforces this with architecture tests that scan imports in portable packages. Prompt ingest is a port (`PromptSource`); PromptPiperCode is an HTTP/file adapter and never a shared database. Generation is a port (`ModelClient`); llama.cpp and vLLM are reached through the OpenAI-compatible HTTP adapter. Coding roles never go through Switchyard. Planning is a port (`PlanningRouter`) that only emits a validated `ExecutionPlan`; hybrid classify/plan HTTP stays in the Switchyard adapter. Each job owns an isolated workspace; agents may only touch paths where `resolved.is_relative_to(workspace.root)`. Execution is an allowlisted, timed host runner with network policy — not an unrestricted shell. Orchestration is a deterministic workflow engine: the orchestrator model may recommend among already-ready tasks and cannot mutate job or task state. Coding agents are logical sessions that share one coder endpoint; they never go through Switchyard. Reviewer output is advisory — expected files and tests decide completion. Hardware detection is a port (`HardwareProvider`); NVIDIA inventory is `nvidia-smi` behind an adapter. The container engine is a port (`ContainerRuntime`); Podman is the default adapter and must never launch `--privileged` containers. Dual-GPU role mapping lives in profile YAML. Detection may suggest a profile and concurrency; it must not change configured limits on its own. The job UI streams audit events over SSE. `BREACH_REPORT.md` records observable actions only — never hidden chain-of-thought. Network policy is visible and editable in Settings.

## Product workflow

```text
PromptPiperCode → Prompt Import → Planning Router
      → ExecutionPlan → Orchestrator → Task Scheduler
      → Coding Agents → Sandboxed Workspace
      → Build/Lint/Test → Repair Loop → Verification
      → Local project + BREACH_REPORT.md → Human review
      → Human performs Git/GitHub operations
```

BreachSDE MUST NOT `git push`, create GitHub repositories or pull requests, upload project code, or configure GitHub authentication.

## Planning modes

- **LOCAL:** request → local planner. No Switchyard.
- **HYBRID:** request → Switchyard classifier → local planner or foundation planner.

No silent local-to-cloud escalation. Coding agents connect directly to local OpenAI-compatible endpoints and never through Switchyard.

External foundation models may receive PromptPiper requirements, the optimized prompt, repository structure, file names, symbol maps, and sanitized architecture information. They do not receive complete private source files unless the user explicitly authorizes that later setting.

## Deterministic control plane

Software (not an LLM) owns:

- task dependency resolution
- job/task state transitions
- retry limits and timeouts
- file permissions, network policy, concurrency
- workspace isolation and completion criteria

LLMs advise on planning, code generation, review, failure interpretation, and context selection. They cannot mutate job state directly.

## Default runtime profile

Reference workstation (not a hard requirement):

- Fedora Linux 43
- RTX 5090 — local planner, coder, reviewer
- RTX 2070 Super — classifier, orchestrator

Software default profile is **`cpu`** so tests and first-run work without a GPU. `infra/profiles/dual-nvidia.yaml` is the reference mapping stored as configuration data. Hardware detection may *suggest* a profile and concurrency; it must not change the configured profile or raise concurrency on its own.

## Local output

Default host root is the OS documents directory plus `BreachSDE/` (typically `Documents/BreachSDE/jobs/` for job workspaces). Paths are resolved with `pathlib` and `platformdirs`. Home-directory prefixes are never hard-coded.

## Phase 1 slice

Phase 1 ships the portable foundation only: domain types, configuration, OS-aware paths, `breach` CLI, FastAPI health API, a basic React shell, and Podman image/compose definitions for `api` and `web`.

Persistence, prompt ingestion, model clients, planning routers, workspace isolation, execution tools, orchestration, agents, and hardware adapters are later phases. See [implementation-plan.md](implementation-plan.md) and [module-map.md](module-map.md).

## Phase 12 validation

End-to-end tests live under `tests/e2e/`: CPU mock golden path, single-GPU and dual-NVIDIA profile YAML, PromptPiper and Switchyard mock HTTP through the API, and unprivileged container definition checks. Live `podman build` is opt-in (`BREACH_BUILD_CONTAINERS=1`).
