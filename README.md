# BreachSDE

Local-first software development environment. AI models plan and write code; deterministic software owns workflow, isolation, and completion.

BreachSDE turns a coding request into an isolated local project: import a prompt, produce a validated execution plan, run coding agents in a sandboxed workspace, lint/test/repair under policy, then hand you a report. Humans review the result and run Git. BreachSDE never `git push`es, never opens GitHub PRs, and never uploads your project.

The default runtime is **CPU and local-only**, so first run and tests work without a GPU, model download, Switchyard, PromptPiper, or the internet. GPU and hybrid planning are configuration, not hard-wired behavior.

## What it does

### Job workflow

```text
Prompt import → plan → orchestrate → isolated workspace
  → coding agents → build/lint/test → repair loop
  → BREACH_REPORT.md → human review → human Git
```

- **Prompt ingest** from New Work (manual text), local PromptPiper artifacts, or PromptPiperCode HTTP. Machine contract is `coding_prompt_spec.json`; the human artifact is `optimized_prompt.md`. BreachSDE does not share PromptPiperCode’s database.
- **Planning** produces a validated `ExecutionPlan` (tasks, dependencies, expected files). Modes:
  - **LOCAL** — local planner only (or a deterministic mock on CPU).
  - **HYBRID** — Switchyard classifier chooses local vs foundation planning. `local_only` refuses foundation; there is no silent cloud escalation.
- **Orchestration** is a deterministic engine: task graph, ready-set, concurrency cap, repair limits. An orchestrator model may *recommend* among already-ready tasks. It cannot change job or task status.
- **Coding agents** are logical sessions that share one local coder endpoint. They never go through Switchyard. They get a repo map, allowlisted file tools, and a reviewer loop. **Expected files and tests decide completion**; reviewer output is advisory.
- **Workspaces** live under the OS documents directory plus `BreachSDE/jobs/{job_id}/` (override with `BREACH_DATA_ROOT`). Agents may only touch paths inside that job root. Snapshots of `project/` are first-class.
- **Execution** is an allowlisted, timed host runner (no unrestricted shell). Coding and testing network are off by default; `local_only` forces them off and forbids dependency downloads.
- **Repair** retries a failed task up to `max_task_repairs`. The job can pause, resume, or cancel from the operator UI.
- **Reports** write `artifacts/BREACH_REPORT.md` and `run_manifest.json` from observable actions only — original request, files, tests, events. No hidden chain-of-thought.

Golden path (CPU mock, no GPU): a FastAPI app with `GET /health` returning `{"status":"ok"}`, pytest, and a README.

### Operator UI

Web shell at `http://127.0.0.1:18781`:

| Page | Capability |
|---|---|
| **Dashboard** | Health, recent jobs, entry into new work |
| **New Work** | Import or paste a prompt and start a job |
| **Jobs** | List jobs; open a job’s pipeline |
| **Job** | Pipeline, current task, agents, files, tests, live SSE audit events, pause/resume/cancel |
| **Models** | Configured OpenAI-compatible endpoints and GPU role mapping |
| **System** | CPU, RAM, disk, GPUs (`nvidia-smi` when present), container runtime, suggested profile |
| **Settings** | Local-only, planning mode, network policy, concurrency (detection never raises your cap) |
| **Reports** | Generated `BREACH_REPORT.md` for a completed job |

API at `http://127.0.0.1:18780` (`/health`, `/jobs`, `/prompts`, `/models`, `/hardware`, `/config`, workspace, execute, orchestrate, agents, SSE, reports).

### Models and hardware

- Talks to **llama.cpp / vLLM / other local servers** through an OpenAI-compatible HTTP adapter (`/v1/chat/completions`). Roles: classifier, orchestrator, planner, coder, reviewer.
- **Coding roles never go through Switchyard.** Switchyard is hybrid planning classify/plan only.
- Software default profile is **`cpu`**. Shipped YAML in `infra/profiles/`:
  - `cpu.yaml` — no model endpoints, empty GPU mapping
  - `single-gpu.yaml` — all roles on one local endpoint
  - `dual-nvidia.yaml` — RTX 2070 Super → classifier/orchestrator; RTX 5090 → planner/coder/reviewer
  - `external-endpoints.yaml` — remote OpenAI-compatible URLs
- Hardware detection (`nvidia-smi`, CPU/RAM) may **suggest** a profile and concurrency. It does not change the configured profile or raise concurrency on its own.

### Isolation and policy

- Portable core: domain types do not import Fedora, Podman, NVIDIA, CUDA, llama.cpp, vLLM, Switchyard, PromptPiper, GitHub, or a vendor SDK. Those sit behind adapters.
- Path safety: `Path.is_relative_to(workspace.root)` (including symlink escape).
- Podman is optional. Images and compose bind `127.0.0.1:18780` / `18781`, default `BREACH_PROFILE=cpu`, volumes with `:Z`, **never `--privileged`**.
- SQLite WAL is the default store, with recovery of in-flight jobs after restart.
- Audit events are persisted and streamed (SSE) for every meaningful transition, command, test, and denial.

### CLI

```text
breach doctor   # Python, Node, optional Podman/NVIDIA; no GPU required
breach build    # install Python packages, frontend deps
breach test     # ruff, mypy, pytest, eslint, tsc, vitest, Vite build
breach run      # API (optional --compose for Podman)
breach stop
breach status   # GET /health
breach models
breach config
```

`python scripts/breachctl.py <command>` works without installing an entry point. Wrappers: `./scripts/build.sh`, `./scripts/test.sh`, `./scripts/run.sh` and matching `.ps1` files.

## Requirements

- Python 3.12+
- Node.js 20+ (frontend)
- Podman (optional; not required for tests)
- GPU / llama.cpp / vLLM / Switchyard / PromptPiperCode (optional; CPU mock path does not need them)

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\Activate.ps1
python -m pip install -U pip
python scripts/breachctl.py build
python scripts/breachctl.py test
python scripts/breachctl.py doctor
python scripts/breachctl.py run
```

- API: `http://127.0.0.1:18780/health`
- Web (dev): `cd apps/web && npm run dev` → `http://127.0.0.1:18781`

Job data default: OS documents directory + `BreachSDE/`. Override with `BREACH_DATA_ROOT`.

## Repository layout

| Path | Role |
|---|---|
| `packages/` | Portable core (domain, config, storage, prompts, models, planning, workspace, execution, orchestration, agents, hardware, reporting) |
| `adapters/` | Replaceable edges (SQLite, filesystem, PromptPiper HTTP, OpenAI-compatible HTTP, Switchyard HTTP, nvidia-smi, Podman) |
| `apps/api` | FastAPI operator API |
| `apps/web` | React operator UI |
| `infra/profiles` | CPU / GPU / external endpoint YAML |
| `infra/containers`, `infra/compose` | Unprivileged api/web images |
| `tests/e2e` | CPU golden path, profile YAML, mock PromptPiper/Switchyard, container policy |

Architecture, module status, and phase history: [docs/architecture.md](docs/architecture.md), [docs/module-map.md](docs/module-map.md), [docs/implementation-plan.md](docs/implementation-plan.md).

Live `podman build` is opt-in (`BREACH_BUILD_CONTAINERS=1`). `breach test` does not pull images or call live GPUs.
