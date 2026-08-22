# Runtime profiles

Profiles configure infrastructure. They do not change domain behavior.

| File | Use |
|---|---|
| `cpu.yaml` | Default software profile. Empty model map. Tests and CPU-only hosts. |
| `single-gpu.yaml` | All roles on one local endpoint (`:18783`). |
| `dual-nvidia.yaml` | Reference workstation mapping (2070 Super classifier/orchestrator on `:18782`, 5090 planner/coder/reviewer on `:18783`). |
| `external-endpoints.yaml` | Remote/OpenAI-compatible endpoints; hybrid planning reserved for Phase 5. |
