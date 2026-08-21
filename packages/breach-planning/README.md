# breach-planning

Produces a validated `ExecutionPlan`. No orchestration, workspace mutation, or coding-agent calls.

Routers: `MockPlanningRouter`, `LocalPlanningRouter` (planner `ModelClient`), `HybridPlanningRouter` (classifier then local or foundation). Switchyard HTTP lives in `adapters/switchyard`.
