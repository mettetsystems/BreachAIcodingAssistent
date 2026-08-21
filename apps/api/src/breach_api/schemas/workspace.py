from pydantic import BaseModel, ConfigDict, Field

from breach_context import RepoMapEntry, SearchHit, SymbolHit


class WorkspaceView(BaseModel):
    model_config = ConfigDict(extra="forbid")

    workspace_id: str
    job_id: str
    root: str
    project: str
    files: list[str] = Field(default_factory=list)
    snapshots: list[str] = Field(default_factory=list)


class WriteWorkspaceFileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str = Field(min_length=1)
    content: str = ""


class SnapshotRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = None


class WorkspaceFileContent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    path: str
    content: str


class RepoContextResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    files: list[RepoMapEntry] = Field(default_factory=list)
    symbols: list[SymbolHit] = Field(default_factory=list)


class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pattern: str = Field(min_length=1)
    limit: int = Field(default=50, ge=1, le=200)


class SearchResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    hits: list[SearchHit] = Field(default_factory=list)
