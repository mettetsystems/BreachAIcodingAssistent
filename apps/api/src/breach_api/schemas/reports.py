from pydantic import BaseModel, Field


class JobReportResponse(BaseModel):
    job_id: str
    markdown: str
    written: bool
    report_path: str | None = None
    manifest_path: str | None = None
    repairs: int = Field(ge=0)
