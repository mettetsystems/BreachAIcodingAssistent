from breach_prompts.composite import CompositePromptSource, RepositoryPromptSource
from breach_prompts.errors import PromptNotFoundError, PromptSourceError, PromptValidationError
from breach_prompts.local import LocalArtifactSource
from breach_prompts.manual import ManualPromptSource, new_manual_prompt_id
from breach_prompts.models import ImportedPrompt, PromptKind, PromptSummary
from breach_prompts.protocol import PromptRepository, PromptSource
from breach_prompts.spec import (
    ArchitecturalRules,
    CodingPromptSpec,
    CoreTaskScope,
    EdgeCasesErrorStrategy,
    InputsOutputsContracts,
    OptimizationTargets,
    ResponseFormatting,
    TechnicalContext,
    spec_from_objective,
)

MockPromptSource = ManualPromptSource

__all__ = [
    "ArchitecturalRules",
    "CodingPromptSpec",
    "CompositePromptSource",
    "CoreTaskScope",
    "EdgeCasesErrorStrategy",
    "ImportedPrompt",
    "InputsOutputsContracts",
    "LocalArtifactSource",
    "ManualPromptSource",
    "MockPromptSource",
    "OptimizationTargets",
    "PromptKind",
    "PromptNotFoundError",
    "PromptRepository",
    "PromptSource",
    "PromptSourceError",
    "PromptSummary",
    "PromptValidationError",
    "RepositoryPromptSource",
    "ResponseFormatting",
    "TechnicalContext",
    "new_manual_prompt_id",
    "spec_from_objective",
]
