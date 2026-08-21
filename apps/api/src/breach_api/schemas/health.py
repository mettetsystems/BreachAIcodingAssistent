from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel

from breach_domain import ComponentStatus, RuntimeProfile

SERVICE_NAME = "breach-sde-api"
API_VERSION = "0.1.0"


class HealthResponse(BaseModel):
    status: Literal["ok"]
    service: str
    version: str
    timestamp: datetime
    profile: RuntimeProfile
    local_only: bool


class SystemHealthResponse(BaseModel):
    api: Literal["ok"]
    storage: ComponentStatus
    models: ComponentStatus
    gpu: ComponentStatus
    container_runtime: ComponentStatus
    promptpiper: ComponentStatus
    switchyard: ComponentStatus
    suggested_profile: RuntimeProfile
    data_root: str
    profile: RuntimeProfile
    local_only: bool
    coding_network: str
    testing_network: str
    dependency_download: bool


def utc_now() -> datetime:
    return datetime.now(UTC)
