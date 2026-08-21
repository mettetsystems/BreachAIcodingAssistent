# breach-execution

Allowlisted command runner for a job `project/` directory. No `shell=True`, no path escape, timeouts, sanitized env, and network policy (coding/testing default **disabled**).

`run_tests` writes `artifacts/test_result.json`. Podman sandboxing is Phase 10.
