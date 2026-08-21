# breach-orchestration

Deterministic workflow engine. It resolves the plan DAG, schedules ready tasks, and enforces repair limits.

The orchestrator model may recommend among already-ready tasks. It cannot change job or task status. Coding agents are Phase 9; this package ships a mock task executor so the golden path can run without a GPU.
