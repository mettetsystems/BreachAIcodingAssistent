from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class OptimizationTargets(BaseModel):
    """Exactly five optional optimization dimensions for prompt tuning."""

    model_config = ConfigDict(extra="forbid")

    richness: str | None = None
    density: str | None = None
    efficiency: str | None = None
    denoising: str | None = None
    deconfliction: str | None = None


class TechnicalContext(BaseModel):
    model_config = ConfigDict(extra="forbid")

    environment: str = ""
    integration_points: list[str] = Field(default_factory=list)
    dependency_policy: str = ""
    forbidden_libraries: list[str] = Field(default_factory=list)


class CoreTaskScope(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_type: str = ""
    objective: str = ""
    out_of_scope: list[str] = Field(default_factory=list)


class InputsOutputsContracts(BaseModel):
    model_config = ConfigDict(extra="forbid")

    inputs: str = ""
    output_contract: str = ""
    examples: list[str] = Field(default_factory=list)


class ArchitecturalRules(BaseModel):
    model_config = ConfigDict(extra="forbid")

    design_patterns: list[str] = Field(default_factory=list)
    coding_style: str = ""
    non_functional: list[str] = Field(default_factory=list)


class EdgeCasesErrorStrategy(BaseModel):
    model_config = ConfigDict(extra="forbid")

    failure_handling: str = ""
    bad_inputs: list[str] = Field(default_factory=list)
    edge_cases: list[str] = Field(default_factory=list)


class ResponseFormatting(BaseModel):
    model_config = ConfigDict(extra="forbid")

    explanation_level: str = ""
    verbosity: str = ""
    extra_artifacts: list[str] = Field(default_factory=list)


class CodingPromptSpec(BaseModel):
    """Machine-readable coding prompt contract (`coding_prompt_spec.json`).

    Matches PromptPiperCode export shape and rejects `unresolved_fields`.
    """

    model_config = ConfigDict(extra="forbid")

    technical_context: TechnicalContext = Field(default_factory=TechnicalContext)
    core_task_scope: CoreTaskScope = Field(default_factory=CoreTaskScope)
    inputs_outputs_contracts: InputsOutputsContracts = Field(
        default_factory=InputsOutputsContracts
    )
    architectural_rules: ArchitecturalRules = Field(default_factory=ArchitecturalRules)
    edge_cases_error_strategy: EdgeCasesErrorStrategy = Field(
        default_factory=EdgeCasesErrorStrategy
    )
    response_formatting: ResponseFormatting = Field(default_factory=ResponseFormatting)
    optimization_targets: OptimizationTargets = Field(default_factory=OptimizationTargets)

    @property
    def objective(self) -> str:
        return self.core_task_scope.objective


def spec_from_objective(objective: str, *, task_type: str = "") -> CodingPromptSpec:
    return CodingPromptSpec(
        core_task_scope=CoreTaskScope(task_type=task_type, objective=objective)
    )
