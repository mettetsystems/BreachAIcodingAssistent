from pydantic import BaseModel, Field

from breach_domain import GpuDevice, ModelRole, RuntimeProfile


class HardwareReport(BaseModel):
    architecture: str
    cpu_model: str
    cpu_cores: int
    ram_bytes: int
    disk_free_bytes: int
    gpus: list[GpuDevice] = Field(default_factory=list)
    driver: str | None = None
    container_engine: str | None = None
    container_available: bool
    container_version: str | None = None
    configured_profile: RuntimeProfile
    suggested_profile: RuntimeProfile
    gpu_role_mapping: dict[str, list[ModelRole]] = Field(default_factory=dict)
    configured_concurrency: int
    recommended_concurrency: int
