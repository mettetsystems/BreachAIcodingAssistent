from pydantic import BaseModel, Field

from breach_domain import ModelRole
from breach_models import ModelEndpointStatus


class ModelsIndexResponse(BaseModel):
    endpoints: list[ModelEndpointStatus]
    gpu_role_mapping: dict[str, list[ModelRole]] = Field(default_factory=dict)
