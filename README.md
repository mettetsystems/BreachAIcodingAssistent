# BreachSDE

Local-first software development environment. AI models plan and write code; deterministic software owns workflow, isolation, and completion.

Phase 1 ships the portable foundation: domain types, configuration, OS-aware paths, the `breach` CLI, a health API, a basic web shell, and Podman definitions.

## Requirements

- Python 3.12+
- Node.js 20+ (frontend)
- Podman (optional; containers are defined but not required for tests)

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

Wrappers: `./scripts/build.sh`, `./scripts/test.sh`, `./scripts/run.sh` and the matching `.ps1` files.

- API: `http://127.0.0.1:18780/health`
- Web (dev): from `apps/web`, `npm run dev` on `http://127.0.0.1:18781`

## Layout

See [docs/architecture.md](docs/architecture.md), [docs/module-map.md](docs/module-map.md), and [docs/implementation-plan.md](docs/implementation-plan.md).

Default job data root is the OS documents directory plus `BreachSDE/`. Override with `BREACH_DATA_ROOT`.

BreachSDE does not push to GitHub. Humans review generated code and run Git operations.
