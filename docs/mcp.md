# MCP server (follow-up)

BreachSDE’s operator control plane is the localhost FastAPI API (`127.0.0.1:18780`) and web UI. An MCP server is **useful** when Cursor or another agent should submit and watch overnight jobs without scraping the UI. It should be a **thin HTTP client**, not a second state machine.

## Status

Not implemented yet. Implement after the overnight queue APIs are stable, as `adapters/mcp` or `apps/mcp`, bound to localhost only.

## Recommended tools

| MCP tool | HTTP |
|---|---|
| `breach_health` | `GET /health` |
| `submit_manual_job` | `POST /prompts/manual` then `POST /prompts/{id}/jobs` |
| `enqueue_job` | `POST /jobs/{id}/queue` |
| `list_queue` | `GET /queue` |
| `list_jobs` | `GET /jobs` |
| `get_job` | `GET /jobs/{id}` |
| `plan_job` | `POST /jobs/{id}/plan` |
| `orchestrate_job` | `POST /jobs/{id}/orchestrate` |
| `pause_job` / `resume_job` / `cancel_job` | matching `POST`s |
| `get_job_events` | `GET /jobs/{id}/events` |
| `get_report` | `GET /jobs/{id}/report` |
| `get_config` / `get_models` | `GET /config`, `GET /models` (read-only by default) |

Optional convenience: `submit_and_queue` = manual prompt → start job with `queue: true`.

## Do not expose

- Workspace file write, execute/command, execute/patch
- Settings that weaken `local_only`
- Anything that implies `git push`, GitHub PRs, or remote multi-user auth

## Constraints

- Localhost only (same trust model as the API)
- Models advise; MCP tools must only call existing `JobService` transitions via HTTP
- Overnight drain uses the API worker; MCP enqueues and observes—it does not reimplement the queue
