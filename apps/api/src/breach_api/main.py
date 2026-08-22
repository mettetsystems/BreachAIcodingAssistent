from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import cast

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from breach_api.hardware_stack import build_hardware_stack
from breach_api.model_stack import build_model_registry
from breach_api.orchestration_stack import build_orchestrator
from breach_api.planning_stack import build_planning_router
from breach_api.prompt_stack import build_prompt_source
from breach_api.routes.agents import router as agents_router
from breach_api.routes.execute import router as execute_router
from breach_api.routes.hardware import router as hardware_router
from breach_api.routes.health import router as health_router
from breach_api.routes.jobs import router as jobs_router
from breach_api.routes.models import router as models_router
from breach_api.routes.orchestration import router as orchestration_router
from breach_api.routes.prompts import router as prompts_router
from breach_api.routes.queue import router as queue_router
from breach_api.routes.reports import router as reports_router
from breach_api.routes.sessions import router as sessions_router
from breach_api.routes.settings import router as settings_router
from breach_api.routes.workspace import router as workspace_router
from breach_api.session_ops import write_handoff_if_complete
from breach_config import AppConfig, PathProvider, jobs_root, load_app_config, sqlite_path
from breach_execution import ExecutionService, HostCommandRunner
from breach_filesystem import PlatformPathProvider
from breach_hardware import ContainerRuntime, HardwareProvider
from breach_models import ModelRegistry
from breach_orchestration import Orchestrator
from breach_orchestration.queue_worker import OvernightQueueWorker
from breach_planning import PlanningRouter
from breach_prompts import ManualPromptSource, PromptSource
from breach_prompts.protocol import PromptRepository
from breach_sqlite import SqliteStores, open_sqlite_stores
from breach_storage import JobService, MemorySessionRepository, SessionService
from breach_switchyard import SwitchyardClient
from breach_workspace import WorkspaceService


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    service = cast(JobService, app.state.job_service)
    configuration = getattr(app.state, "configuration", None)
    config = cast(AppConfig, app.state.config)
    if configuration is not None:
        await configuration.save_runtime(config.to_runtime_configuration())
    await service.recover_in_flight()
    await service.requeue_auto_run_paused()
    worker = getattr(app.state, "queue_worker", None)
    if worker is not None:
        worker.start()
    yield
    if worker is not None:
        await worker.stop()
    closer = getattr(app.state, "close_storage", None)
    if callable(closer):
        closer()
    prompt_source = getattr(app.state, "prompt_source", None)
    aclose = getattr(prompt_source, "aclose", None)
    if callable(aclose):
        await aclose()
    model_registry = getattr(app.state, "model_registry", None)
    registry_close = getattr(model_registry, "aclose", None)
    if callable(registry_close):
        await registry_close()
    switchyard = getattr(app.state, "switchyard_client", None)
    switchyard_close = getattr(switchyard, "aclose", None)
    if callable(switchyard_close):
        await switchyard_close()


def create_app(
    config: AppConfig | None = None,
    path_provider: PathProvider | None = None,
    job_service: JobService | None = None,
    session_service: SessionService | None = None,
    prompt_source: PromptSource | None = None,
    prompt_store: PromptRepository | None = None,
    model_registry: ModelRegistry | None = None,
    planning_router: PlanningRouter | None = None,
    workspace_service: WorkspaceService | None = None,
    execution_service: ExecutionService | None = None,
    orchestrator: Orchestrator | None = None,
    hardware_provider: HardwareProvider | None = None,
    container_runtime: ContainerRuntime | None = None,
    switchyard_client: SwitchyardClient | None = None,
) -> FastAPI:
    resolved = config if config is not None else load_app_config()
    provider = path_provider if path_provider is not None else PlatformPathProvider()
    close_storage: Callable[[], None] | None = None
    configuration = None
    stores: SqliteStores | None = None
    if job_service is None:
        stores = open_sqlite_stores(sqlite_path(resolved.resolved_data_root(provider)))
        job_service = stores.job_service()
        configuration = stores.configuration
        close_storage = stores.close
        if prompt_store is None:
            prompt_store = stores.prompts
        if session_service is None:
            session_service = stores.session_service(job_service)
    if prompt_store is None:
        prompt_store = ManualPromptSource()
    if session_service is None:
        session_service = SessionService(MemorySessionRepository(), job_service)
    if prompt_source is None:
        prompt_source = build_prompt_source(resolved, prompt_store)
    if model_registry is None:
        model_registry = build_model_registry(resolved)
    if planning_router is None:
        planning_router, built_switchyard = build_planning_router(resolved, model_registry)
        if switchyard_client is None:
            switchyard_client = built_switchyard
    if workspace_service is None:
        workspace_service = WorkspaceService(jobs_root(resolved.resolved_data_root(provider)))
    if execution_service is None:
        execution_service = ExecutionService(
            job_service,
            workspace_service,
            HostCommandRunner(workspace_service),
            resolved.network.to_domain(),
            local_only=resolved.local_only,
        )
    if orchestrator is None:
        orchestrator = build_orchestrator(
            resolved,
            job_service,
            workspace_service,
            model_registry,
            execution_service,
        )
    hardware_provider, container_runtime = build_hardware_stack(
        resolved,
        provider,
        hardware_provider,
        container_runtime,
    )

    async def _after_queue_job(job_id: str) -> None:
        await write_handoff_if_complete(
            jobs=job_service,
            sessions=session_service,
            workspaces=workspace_service,
            prompts=prompt_store,
            job_id=job_id,
        )

    queue_worker: OvernightQueueWorker | None = OvernightQueueWorker(
        job_service,
        prompt_store,
        planning_router,
        orchestrator,
        max_job_concurrency=resolved.max_job_concurrency,
        after_job=_after_queue_job,
    )
    if not resolved.queue_worker_enabled:
        queue_worker = None

    app = FastAPI(title="BreachSDE API", version="0.1.0", lifespan=_lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[resolved.web_origin],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.state.config = resolved
    app.state.path_provider = provider
    app.state.job_service = job_service
    app.state.session_service = session_service
    app.state.prompt_source = prompt_source
    app.state.prompt_store = prompt_store
    app.state.model_registry = model_registry
    app.state.planning_router = planning_router
    app.state.switchyard_client = switchyard_client
    app.state.workspace_service = workspace_service
    app.state.execution_service = execution_service
    app.state.orchestrator = orchestrator
    app.state.hardware_provider = hardware_provider
    app.state.container_runtime = container_runtime
    app.state.configuration = configuration
    app.state.close_storage = close_storage
    app.state.queue_worker = queue_worker
    app.include_router(health_router)
    app.include_router(jobs_router)
    app.include_router(sessions_router)
    app.include_router(queue_router)
    app.include_router(workspace_router)
    app.include_router(execute_router)
    app.include_router(orchestration_router)
    app.include_router(agents_router)
    app.include_router(prompts_router)
    app.include_router(models_router)
    app.include_router(hardware_router)
    app.include_router(settings_router)
    app.include_router(reports_router)
    return app


_APP: FastAPI | None = None


def __getattr__(name: str) -> FastAPI:
    global _APP
    if name == "app":
        if _APP is None:
            _APP = create_app()
        return _APP
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
