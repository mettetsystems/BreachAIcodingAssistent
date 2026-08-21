# breach-workspace

Each job gets `project/`, `artifacts/`, `logs/`, and `snapshots/` under `Documents/BreachSDE/jobs/{job_id}/`.

All resolved paths must satisfy `Path.is_relative_to(workspace.root)`. Writes are limited to `project/`. No command execution (Phase 7).
