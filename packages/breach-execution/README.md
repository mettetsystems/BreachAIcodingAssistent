# breach-execution

Allowlisted command runner for a job `project/` directory. No `shell=True`, no path escape, timeouts, sanitized env, and network policy (coding/testing default **disabled**).

`run_tests` writes `artifacts/test_result.json`. Job commands still run on the host. Podman is the compose runtime (Phase 10), not a command sandbox.
