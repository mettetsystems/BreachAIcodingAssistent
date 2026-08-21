from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import cast

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from breach_api.model_stack import build_model_registry
from breach_api.planning_stack import build_planning_router
from breach_api.prompt_stack import build_prompt_source
from breach_api.routes.execute import router as execute_router
from breach_api.routes.health import router as health_router
from breach_api.routes.jobs import router as jobs_router
from breach_api.routes.models import router as models_router
from breach_api.routes.prompts import router as prompts_router
from breach_api.routes.workspace import router as workspace_router
from breach_config import AppConfig, PathProvider, jobs_root, load_app_config, sqlite_path
from breach_execution import ExecutionService, HostCommandRunner
from breach_filesystem import PlatformPathProvider
from breach_models import ModelRegistry
from breach_planning import PlanningRouter
from breach_prompts import ManualPromptSource, PromptSource
from breach_prompts.protocol import PromptRepository
from breach_sqlite import SqliteStores, open_sqlite_stores
from breach_storage import JobService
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
    yield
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
    prompt_source: PromptSource | None = None,
    prompt_store: PromptRepository | None = None,
    model_registry: ModelRegistry | None = None,
    planning_router: PlanningRouter | None = None,
    workspace_service: WorkspaceService | None = None,
    execution_service: ExecutionService | None = None,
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
    if prompt_store is None:
        prompt_store = ManualPromptSource()
    if prompt_source is None:
        prompt_source = build_prompt_source(resolved, prompt_store)
    if model_registry is None:
        model_registry = build_model_registry(resolved)
    switchyard_client: SwitchyardClient | None = None
    if planning_router is None:
        planning_router, switchyard_client = build_planning_router(resolved, model_registry)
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
    app.state.prompt_source = prompt_source
    app.state.prompt_store = prompt_store
    app.state.model_registry = model_registry
    app.state.planning_router = planning_router
    app.state.switchyard_client = switchyard_client
    app.state.workspace_service = workspace_service
    app.state.execution_service = execution_service
    app.state.configuration = configuration
    app.state.close_storage = close_storage
    app.include_router(health_router)
    app.include_router(jobs_router)
    app.include_router(workspace_router)
    app.include_router(execute_router)
    app.include_router(prompts_router)
    app.include_router(models_router)
    return app


_APP: FastAPI | None = None


def __getattr__(name: str) -> FastAPI:
    global _APP
    if name == "app":
        if _APP is None:
            _APP = create_app()
        return _APP
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
