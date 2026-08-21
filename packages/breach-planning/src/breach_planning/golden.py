from breach_domain import ExecutionPlan, ExecutionTask, RiskLevel


def golden_health_plan(*, title: str = "Health API") -> ExecutionPlan:
    """Deterministic CPU golden-path plan: FastAPI GET /health."""
    return ExecutionPlan(
        plan_version="1",
        summary=f"Build {title}: FastAPI GET /health returning status ok, with pytest and README.",
        assumptions=["local-only workstation", "no GPU required for this mock plan"],
        architecture_decisions=["FastAPI", "pytest", "small portable package layout"],
        tasks=[
            ExecutionTask(
                task_id="scaffold",
                title="Scaffold FastAPI app",
                objective="Create a FastAPI app whose GET /health returns {\"status\":\"ok\"}.",
                expected_files=["app/main.py", "pyproject.toml"],
                acceptance_criteria=["GET /health returns JSON status ok"],
                suggested_tests=["pytest"],
                risk_level=RiskLevel.LOW,
                parallelizable=False,
            ),
            ExecutionTask(
                task_id="tests",
                title="Add pytest coverage",
                objective="Prove GET /health returns {\"status\":\"ok\"}.",
                dependencies=["scaffold"],
                expected_files=["tests/test_health.py"],
                acceptance_criteria=["pytest passes"],
                suggested_tests=["pytest"],
                risk_level=RiskLevel.LOW,
                parallelizable=True,
            ),
            ExecutionTask(
                task_id="docs",
                title="Write README",
                objective="Document how to install, run, and test the health API.",
                dependencies=["scaffold"],
                expected_files=["README.md"],
                acceptance_criteria=["README explains run and test commands"],
                suggested_tests=[],
                risk_level=RiskLevel.LOW,
                parallelizable=True,
            ),
        ],
        final_validation=[
            "pytest passes",
            "GET /health returns {\"status\":\"ok\"}",
        ],
    )
