from typing import cast

from fastapi import APIRouter, HTTPException, Request

from breach_api.schemas.execute import (
    ApplyPatchRequest,
    CommandResponse,
    PatchResult,
    RunCommandRequest,
    RunTestsRequest,
    TestResponse,
)
from breach_execution import (
    CommandDeniedError,
    CommandRequest,
    CommandTimeoutError,
    ExecutionError,
    ExecutionService,
    PatchError,
)
from breach_execution.schemas import CommandPurpose
from breach_storage import JobNotFoundError
from breach_workspace import WorkspaceMissingError

router = APIRouter(prefix="/jobs", tags=["execute"])


def _execution(request: Request) -> ExecutionService:
    return cast(ExecutionService, request.app.state.execution_service)


@router.post("/{job_id}/execute/command", response_model=CommandResponse)
async def run_job_command(
    request: Request, job_id: str, body: RunCommandRequest
) -> CommandResponse:
    purpose: CommandPurpose = "testing" if body.purpose == "testing" else "coding"
    try:
        result = await _execution(request).run_command(
            job_id,
            CommandRequest(
                argv=body.argv,
                timeout_seconds=body.timeout_seconds,
                purpose=purpose,
            ),
        )
        return CommandResponse(result=result)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except WorkspaceMissingError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except CommandDeniedError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except CommandTimeoutError as exc:
        raise HTTPException(status_code=504, detail=str(exc)) from exc


@router.post("/{job_id}/execute/tests", response_model=TestResponse)
async def run_job_tests(
    request: Request, job_id: str, body: RunTestsRequest | None = None
) -> TestResponse:
    timeout = body.timeout_seconds if body is not None else 60
    try:
        result = await _execution(request).run_tests(job_id, timeout_seconds=timeout)
        return TestResponse(result=result)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except WorkspaceMissingError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except CommandDeniedError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.get("/{job_id}/execute/tests", response_model=TestResponse)
async def get_job_tests(request: Request, job_id: str) -> TestResponse:
    try:
        result = await _execution(request).get_test_result(job_id)
        return TestResponse(result=result)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except WorkspaceMissingError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ExecutionError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{job_id}/execute/patch", response_model=PatchResult)
async def patch_job(request: Request, job_id: str, body: ApplyPatchRequest) -> PatchResult:
    try:
        changed = await _execution(request).apply_patch(job_id, body.diff)
        return PatchResult(changed=changed)
    except JobNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except WorkspaceMissingError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PatchError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
