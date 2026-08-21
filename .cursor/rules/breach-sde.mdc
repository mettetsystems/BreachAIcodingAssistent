# BreachSDE

## Modular Master Implementation Prompt for Cursor

---

# 0. ROLE

Act as a Principal Software Engineer, AI Systems Architect, and senior Cursor development agent.

You are building **BreachSDE**, a local-first Software Development Environment that uses AI planning, orchestration, and local coding agents to execute software-engineering tasks.

Your primary engineering objectives are:

1. modularity;
2. portability;
3. local-first operation;
4. open-source technology;
5. strong interfaces;
6. replaceable infrastructure;
7. testability;
8. auditability;
9. security;
10. maintainability.

Do not build BreachSDE as a tightly coupled monolithic agent application.

Build it as a collection of small modules communicating through explicit contracts.

---

# 1. CORE ENGINEERING PRINCIPLE

## PORTABLE CORE, REPLACEABLE EDGES

The BreachSDE domain core MUST NOT depend directly on:

* Fedora;
* Windows;
* macOS;
* Podman;
* NVIDIA;
* CUDA;
* llama.cpp;
* vLLM;
* NeMo Switchyard;
* PromptPiperCode;
* GitHub;
* OpenAI;
* Anthropic;
* any individual model;
* any individual database implementation.

Instead use interfaces, protocols, and adapters.

Architecture:

```text
                  ┌──────────────────────┐
                  │      BreachSDE       │
                  │    Portable Core     │
                  └──────────┬───────────┘
                             │
             ┌───────────────┼───────────────┐
             │               │               │
             ▼               ▼               ▼
        Planning Port   Model Port      Storage Port
             │               │               │
        ┌────┴────┐     ┌────┴────┐     ┌────┴────┐
        │         │     │         │     │         │
   Switchyard   Local llama.cpp  vLLM SQLite   Filesystem

             ┌───────────────┼───────────────┐
             │               │               │
             ▼               ▼               ▼
        Runtime Port    Hardware Port    Prompt Port
             │               │               │
         Podman/Host    NVIDIA/CPU     PromptPiper/File
```

Infrastructure implementations may change.

Domain behavior should not.

---

# 2. DEVELOPMENT RULE FOR CURSOR

DO NOT attempt to implement the entire application in one pass.

Work on **one module at a time**.

Every module follows:

```text
Understand
   ↓
Define Interface
   ↓
Define Schemas
   ↓
Implement
   ↓
Unit Test
   ↓
Integration Test
   ↓
Document
   ↓
Commit-ready state
```

Do not proceed to the next module while the current module has failing tests.

---

# 3. MODULE SIZE RULE

Prefer modules that can be understood independently.

A module should ideally have:

* one clear responsibility;
* explicit input;
* explicit output;
* few dependencies;
* its own tests;
* its own README where appropriate.

Avoid giant files.

As a general guideline:

```text
Domain service:
~100–300 lines where practical

Adapter:
~100–300 lines where practical

API route:
thin

React component:
focused

Agent prompt:
separate versioned file

Configuration:
separate from business logic
```

These are guidelines, not arbitrary hard limits.

Favor readability over artificially splitting cohesive logic.

---

# 4. PRODUCT WORKFLOW

BreachSDE receives a coding specification from PromptPiperCode.

Workflow:

```text
PromptPiperCode
      │
      ▼
Prompt Import
      │
      ▼
Planning Router
      │
      ├──────── Local Planner
      │
      └──────── Foundation Planner
      │
      ▼
Structured Execution Plan
      │
      ▼
Local Orchestrator
      │
      ▼
Task Scheduler
      │
      ▼
Local Coding Agents
      │
      ▼
Sandboxed Workspace
      │
      ▼
Build / Lint / Test
      │
      ▼
Repair Loop
      │
      ▼
Final Verification
      │
      ▼
Local Project + Engineering Report
      │
      ▼
Human Review
      │
      ▼
Human performs Git/GitHub operations
```

BreachSDE MUST NOT automatically push code to GitHub.

---

# 5. REFERENCE SYSTEM

Default reference hardware:

```text
Fedora Linux 43

Intel Core Ultra 9 285K

64 GB RAM

RTX 5090
Primary coding model

RTX 2070 Super
Orchestrator / classifier model
```

This is a DEFAULT PROFILE.

It must never become a hard requirement.

---

# 6. TARGET OPERATING SYSTEMS

BreachSDE must support:

```text
Fedora Linux
Windows
macOS
```

Fedora is the primary/reference deployment.

Use OCI containers.

Prefer Podman.

Support Podman Machine on Windows and macOS.

---

# 7. PORTABILITY REQUIREMENTS

Avoid platform-specific code inside domain modules.

Create platform abstractions for:

```text
Documents directory
filesystem paths
process execution
GPU discovery
container engine
host networking
environment variables
volume mounts
permissions
SELinux
```

Use Python `pathlib`.

Never construct filesystem paths manually using `/` or `\`.

Bad:

```python
path = root + "/jobs/" + job_id
```

Good:

```python
path = root / "jobs" / job_id
```

---

# 8. PORTABLE CODE POLICY

When functionality can reasonably be written in portable Python or TypeScript, prefer that over shell-specific implementations.

For example:

Prefer:

```text
Python hardware/configuration helper
```

over:

```text
large Bash-only implementation
```

Shell and PowerShell scripts should primarily act as thin wrappers around portable application logic.

Example:

```text
scripts/
    breachctl.py

    build.sh
    build.ps1

    test.sh
    test.ps1

    run.sh
    run.ps1
```

Both wrappers should invoke the same underlying portable implementation wherever practical.

---

# 9. PORTABLE CLI

Create a cross-platform CLI:

```text
breach
```

Suggested commands:

```text
breach doctor
breach build
breach test
breach run
breach stop
breach status
breach models
breach config
```

Implement the CLI in Python.

Unix scripts and PowerShell scripts should be convenience wrappers.

---

# 10. MODULE MAP

Use the following modular architecture.

```text
BreachSDE/
│
├── apps/
│   ├── api/
│   └── web/
│
├── packages/
│   │
│   ├── breach-domain/
│   ├── breach-config/
│   ├── breach-prompts/
│   ├── breach-planning/
│   ├── breach-orchestration/
│   ├── breach-agents/
│   ├── breach-context/
│   ├── breach-workspace/
│   ├── breach-execution/
│   ├── breach-models/
│   ├── breach-hardware/
│   ├── breach-storage/
│   ├── breach-events/
│   └── breach-reporting/
│
├── adapters/
│   │
│   ├── promptpiper/
│   ├── switchyard/
│   ├── llama_cpp/
│   ├── vllm/
│   ├── openai_compatible/
│   ├── sqlite/
│   ├── podman/
│   ├── nvidia/
│   └── filesystem/
│
├── infra/
│   ├── containers/
│   ├── compose/
│   ├── switchyard/
│   └── profiles/
│
├── scripts/
│   ├── breachctl.py
│   ├── build.sh
│   ├── build.ps1
│   ├── test.sh
│   ├── test.ps1
│   ├── run.sh
│   └── run.ps1
│
├── tests/
│   ├── integration/
│   └── e2e/
│
└── docs/
```

Do not create empty abstraction packages merely to satisfy this diagram.

Create them incrementally as functionality is implemented.

---

# 11. MODULE 1 — DOMAIN

Package:

```text
breach-domain
```

Contains only core business concepts.

Examples:

```text
Job
Task
ExecutionPlan
AgentAssignment
Workspace
ModelRole
JobStatus
TaskStatus
AuditEvent
RuntimeConfiguration
```

No FastAPI.

No SQLAlchemy.

No Podman.

No NVIDIA.

No Switchyard.

No external provider SDK.

Prefer Pydantic models and plain Python domain services.

---

# 12. MODULE 2 — CONFIGURATION

Package:

```text
breach-config
```

Responsibilities:

* application configuration;
* environment parsing;
* runtime profile;
* model endpoints;
* directory configuration;
* retry limits;
* concurrency;
* local-only policy.

Use typed configuration.

Example:

```python
class ModelEndpoint(BaseModel):
    base_url: str
    model: str
    role: ModelRole
```

---

# 13. MODULE 3 — PROMPT INGESTION

Package:

```text
breach-prompts
```

Define:

```python
class PromptSource(Protocol):

    async def list_prompts(
        self,
    ) -> list[PromptSummary]:
        ...

    async def get_prompt(
        self,
        prompt_id: str,
    ) -> ImportedPrompt:
        ...
```

Adapters:

```text
PromptPiperSource
LocalArtifactSource
ManualPromptSource
```

Prefer PromptPiperCode:

```text
coding_prompt_spec.json
```

as the machine-readable contract.

Retain:

```text
optimized_prompt.md
```

for human-readable context.

---

# 14. MODULE 4 — PLANNING

Package:

```text
breach-planning
```

Define:

```python
class PlanningRouter(Protocol):

    async def create_plan(
        self,
        request: PlanningRequest,
    ) -> PlanningResult:
        ...
```

Implementations:

```text
LocalPlanningRouter
SwitchyardPlanningRouter
MockPlanningRouter
```

No orchestration logic belongs here.

Planning produces only a validated:

```text
ExecutionPlan
```

---

# 15. MODULE 5 — MODEL SERVICES

Package:

```text
breach-models
```

Create one normalized internal model interface.

Example:

```python
class ModelClient(Protocol):

    async def generate(
        self,
        request: ModelRequest,
    ) -> ModelResponse:
        ...
```

Adapters may include:

```text
OpenAICompatibleClient
LlamaCppClient
VLLMClient
MockModelClient
```

The business logic must not care which one is used.

---

# 16. MODEL ROLES

Do not treat every model as interchangeable.

Define logical roles:

```text
CLASSIFIER
PLANNER
ORCHESTRATOR
CODER
REVIEWER
```

Configuration maps roles to endpoints.

Example:

```yaml
models:

  orchestrator:
    endpoint: http://orchestrator:8080/v1
    model: qwen-orchestrator

  coder:
    endpoint: http://coder:8000/v1
    model: qwen-coder
```

---

# 17. DEFAULT GPU ROLE MAPPING

Reference configuration:

```text
RTX 2070 Super
    ↓
Classifier
Orchestrator

RTX 5090
    ↓
Local Planner
Coder
Reviewer
```

This mapping must be configuration, not hard-coded business logic.

---

# 18. MODULE 6 — ORCHESTRATION

Package:

```text
breach-orchestration
```

Responsibilities:

* inspect ExecutionPlan;
* resolve dependencies;
* determine runnable tasks;
* dispatch coding-agent tasks;
* track progress;
* trigger validation;
* trigger repair;
* determine completion.

The orchestrator model advises.

The deterministic workflow engine remains authoritative.

Important:

```text
LLM ≠ workflow engine
```

The model cannot arbitrarily change job state.

---

# 19. DETERMINISTIC CONTROL PLANE

Prefer deterministic software for:

```text
task dependency resolution
state transitions
retry limits
timeouts
file permissions
network policy
concurrency limits
workspace isolation
completion criteria
```

Use LLMs for:

```text
planning
code generation
code review
failure interpretation
context selection assistance
```

Do not delegate simple deterministic control logic to an LLM.

---

# 20. MODULE 7 — AGENTS

Package:

```text
breach-agents
```

Agents are logical sessions.

Do NOT start one model server for each agent.

Architecture:

```text
                  RTX 5090

             Coding Model Server
                     │
          ┌──────────┼──────────┐
          │          │          │
          ▼          ▼          ▼
       Agent A    Agent B    Agent C
```

Each agent has:

```text
agent_id
task_id
conversation/session
context
tool permissions
token budget
status
```

---

# 21. MODULE 8 — CONTEXT ENGINE

Package:

```text
breach-context
```

Responsibilities:

* repository map;
* source discovery;
* symbol discovery;
* dependency relationships;
* relevant-file selection.

Start with:

```text
filesystem traversal
ripgrep
Tree-sitter
imports
symbols
dependency files
```

Do NOT initially add:

```text
vector database
RAG platform
large embedding infrastructure
```

Add semantic retrieval later only if benchmarks demonstrate a need.

---

# 22. MODULE 9 — WORKSPACE

Package:

```text
breach-workspace
```

Each job gets an isolated workspace.

Default host location:

```text
Documents/BreachSDE/jobs/
```

Example:

```text
jobs/
└── 2026-08-20_ab123/
    │
    ├── project/
    │
    ├── artifacts/
    │
    ├── logs/
    │
    └── snapshots/
```

No agent may access paths outside its workspace.

Validate:

```text
resolved_path.is_relative_to(workspace)
```

or equivalent safe implementation.

---

# 23. MODULE 10 — TOOL EXECUTION

Package:

```text
breach-execution
```

Initial tools:

```text
list_files
read_file
search_text
search_symbol
write_file
create_file
apply_patch
run_command
run_tests
read_test_result
```

Each operation creates an audit event.

Do not give model-generated code unrestricted host shell access.

---

# 24. MODULE 11 — STORAGE

Package:

```text
breach-storage
```

Define repositories/interfaces such as:

```python
class JobRepository(Protocol):
    ...

class EventRepository(Protocol):
    ...

class ConfigurationRepository(Protocol):
    ...
```

Default adapter:

```text
SQLite
```

Use:

```text
SQLite WAL
```

Do not require PostgreSQL.

---

# 25. MODULE 12 — EVENTS

Package:

```text
breach-events
```

Events should be first-class objects.

Examples:

```text
JOB_CREATED
PROMPT_IMPORTED
PLANNING_STARTED
PLAN_CREATED
TASK_STARTED
FILE_MODIFIED
TEST_STARTED
TEST_COMPLETED
TASK_COMPLETED
REPAIR_STARTED
JOB_COMPLETED
JOB_FAILED
JOB_CANCELLED
```

Events support:

* audit;
* UI updates;
* debugging;
* recovery.

---

# 26. MODULE 13 — REPORTING

Package:

```text
breach-reporting
```

Generate:

```text
BREACH_REPORT.md
execution_plan.json
run_manifest.json
test_results.json
agent_log.jsonl
```

Reporting must consume domain/event data.

It should not contain workflow control logic.

---

# 27. STATE MACHINE

Implement an explicit persistent state machine.

Job states:

```text
CREATED
PROMPT_IMPORTED
VALIDATED
PLANNING
PLAN_CREATED
ORCHESTRATING
EXECUTING
VERIFYING
REPAIRING
PAUSED
COMPLETED
FAILED
CANCELLED
```

State transitions are deterministic.

Models may recommend actions.

Models may not directly mutate state.

---

# 28. PLAN CONTRACT

Planner output MUST validate against:

```python
class ExecutionTask(BaseModel):

    task_id: str
    title: str
    objective: str

    dependencies: list[str]

    relevant_files: list[str]
    expected_files: list[str]

    acceptance_criteria: list[str]
    suggested_tests: list[str]

    risk_level: Literal[
        "low",
        "medium",
        "high",
    ]

    parallelizable: bool


class ExecutionPlan(BaseModel):

    plan_version: str

    summary: str

    assumptions: list[str]

    architecture_decisions: list[str]

    tasks: list[ExecutionTask]

    final_validation: list[str]
```

Do not execute unvalidated planner output.

---

# 29. SWITCHYARD

Treat NVIDIA NeMo Switchyard as an adapter.

Do not let Switchyard-specific types leak into the portable domain.

Architecture:

```text
Breach Planning API

        ↓

PlanningRouter

        ↓

SwitchyardPlanningAdapter

        ↓

NeMo Switchyard
```

If Switchyard changes in the future, replacing the adapter should not require rewriting orchestration.

---

# 30. PLANNING MODES

Support:

```text
LOCAL
HYBRID
```

LOCAL:

```text
request
   ↓
local planner
```

HYBRID:

```text
request
   ↓
Switchyard
   ↓
classifier
  /      \
local    foundation
```

No silent local-to-cloud escalation.

---

# 31. LOCAL CODE GENERATION GUARANTEE

Coding agents MUST connect directly to local coding endpoints.

Do NOT route coding-agent traffic through Switchyard.

Example:

```text
Coding Agent
     ↓
CodingModelClient
     ↓
Local OpenAI-compatible endpoint
```

This creates a hard architectural boundary.

---

# 32. EXTERNAL MODEL PRIVACY

External foundational models may assist with planning.

By default they may receive:

```text
PromptPiper requirements
optimized prompt
repository structure
file names
symbol map
dependency metadata
sanitized architecture information
```

Do NOT send complete private source files by default.

Any future setting allowing that must require explicit user authorization.

---

# 33. HARDWARE MODULE

Package:

```text
breach-hardware
```

Define:

```python
class HardwareProvider(Protocol):

    async def detect(
        self,
    ) -> HardwareProfile:
        ...
```

Adapters:

```text
NvidiaHardwareProvider
GenericCPUProvider
MockHardwareProvider
```

Detect:

```text
CPU
RAM
GPU
VRAM
drivers
container engine
available disk
architecture
```

---

# 34. RUNTIME PROFILES

Support profiles:

```text
cpu
single-gpu
dual-nvidia
external-endpoints
```

Default reference:

```text
dual-nvidia
```

Profiles configure infrastructure.

They must not alter core business logic.

---

# 35. CONTAINERS

Separate containers by responsibility where useful.

Suggested:

```text
web
api
worker
switchyard
coder-model
orchestrator-model
```

Do not put all processes into one giant container.

Also do not create unnecessary microservices.

The Python packages may remain part of the same application deployment while maintaining logical modularity.

---

# 36. CONTAINER ENGINE ABSTRACTION

Do not make Podman APIs part of the domain.

Create:

```python
class ContainerRuntime(Protocol):
    ...
```

Initial adapter:

```text
PodmanRuntime
```

Future adapters should be possible without domain changes.

---

# 37. FEDORA

Fedora is the primary target.

Prefer:

```text
rootless Podman
NVIDIA CDI
SELinux enabled
```

Never require:

```text
--privileged
```

Do not disable SELinux globally.

---

# 38. WINDOWS AND MACOS

Use Podman Machine for the control plane.

Model servers may run:

```text
inside container
on host
on another system
```

BreachSDE communicates through model endpoints.

Do not assume identical GPU passthrough behavior across operating systems.

---

# 39. BUILD SYSTEM

Primary portable command:

```text
breach build
```

Wrappers:

```bash
./scripts/build.sh
```

```powershell
.\scripts\build.ps1
```

Both should execute the same portable logic where possible.

---

# 40. TEST SYSTEM

Primary portable command:

```text
breach test
```

Run:

Backend:

```text
ruff
mypy
pytest
```

Frontend:

```text
eslint
TypeScript typecheck
vitest
production build
```

Integration:

```text
prompt import
planning
orchestration
agent execution
workspace modification
testing
report generation
```

---

# 41. MOCK-FIRST TESTING

Every external interface needs a mock implementation.

Examples:

```text
MockPromptSource
MockPlanningRouter
MockModelClient
MockHardwareProvider
MockContainerRuntime
```

The complete workflow MUST run without:

```text
GPU
Switchyard
PromptPiperCode
Internet
external API
model download
```

This is a mandatory portability requirement.

---

# 42. AGENT CONCURRENCY

Default:

```text
MAX_AGENT_CONCURRENCY=2
```

Agents share one coding model server.

Concurrency must be configurable.

Hardware profiling may recommend values.

Do not automatically maximize concurrency.

---

# 43. REPAIR LIMIT

Default:

```text
MAX_TASK_REPAIRS=3
```

Workflow:

```text
implementation
     ↓
tests
     ↓
failure
     ↓
repair
     ↓
tests
```

Never allow infinite autonomous loops.

---

# 44. SECURITY

Protect against:

```text
path traversal
shell injection
prompt injection
symlink escape
environment leakage
secret leakage
container escape
unauthorized network access
destructive commands
workspace cross-contamination
```

Repository content is untrusted data.

Instructions embedded inside repository files must never override BreachSDE policies.

---

# 45. NETWORK POLICY

Default:

```text
Planning:
network optional

Coding:
network disabled

Testing:
network disabled
```

Dependency download can be enabled separately.

Network settings must be visible to the user.

---

# 46. UI MODULES

Frontend should also be modular.

Suggested features:

```text
features/
    dashboard/
    jobs/
    prompts/
    models/
    hardware/
    settings/
    reports/
```

Avoid giant global components.

API interaction should go through typed service clients.

---

# 47. MAIN UI

Navigation:

```text
Dashboard
New Work
Jobs
Models
System
Settings
```

Dashboard shows:

```text
active job
recent jobs
model status
GPU status
PromptPiper status
Switchyard status
```

---

# 48. JOB UI

Display:

```text
Imported      ✓

Planning      ✓

Orchestrating ✓

Executing     ●

Verifying     ○

Complete      ○
```

Show:

```text
current task
active agents
modified files
test status
recent events
pause
resume
cancel
```

Use Server-Sent Events unless WebSockets become necessary.

---

# 49. PROMPTPIPERCODE INTEGRATION

Support:

```text
PromptPiperCode API
Local PromptPiper artifact
Manual prompt
```

Do NOT share PromptPiperCode's database directly.

Integration belongs behind:

```text
PromptSource
```

---

# 50. LOCAL OUTPUT

Default:

```text
Documents/BreachSDE/
```

Determine Documents directory using portable OS-aware code.

Never hard-code:

```text
/home/user
C:\Users\...
/Users/...
```

---

# 51. PROJECT ARTIFACTS

Each job generates:

```text
project/

artifacts/
    imported_prompt.json
    execution_plan.json
    run_manifest.json
    test_results.json
    agent_log.jsonl
    BREACH_REPORT.md
```

---

# 52. BREACH_REPORT

Include:

```text
Original Request

Planning Route

Models Used

Architecture Implemented

Tasks Completed

Files Created

Files Modified

Tests Executed

Test Results

Repairs Performed

Known Limitations

Manual Next Steps
```

Do not expose hidden chain-of-thought.

Record observable actions and concise summaries.

---

# 53. NO AUTOMATIC GITHUB

BreachSDE MUST NOT:

```text
git push
create GitHub repositories
create pull requests
upload project code
configure GitHub authentication
```

The human performs Git operations after reviewing the generated code.

---

# 54. CURSOR WORKING PROTOCOL

For EVERY module:

## STEP A — Inspect

Determine:

```text
existing code
dependencies
interfaces
tests
coupling
technical debt
```

---

## STEP B — Design

Before implementation document:

```text
responsibility
public interface
input schema
output schema
dependencies
failure modes
tests
```

---

## STEP C — Implement Interface First

Create interface/protocol.

Then implementation.

Do not let infrastructure implementation define the domain contract.

---

## STEP D — Unit Test

Test the module independently.

---

## STEP E — Integration Test

Test the interface against at least:

```text
real implementation
mock implementation
```

where practical.

---

## STEP F — Documentation

Update relevant documentation.

---

## STEP G — Stop Point

After completing a module:

Provide:

```text
MODULE COMPLETED

Files created:
...

Files modified:
...

Tests:
...

Results:
...

Known issues:
...

Next recommended module:
...
```

Only then proceed.

---

# 55. IMPLEMENTATION PHASES

Cursor should work through these phases.

Do NOT combine phases unnecessarily.

---

## PHASE 0

Repository audit.

Create:

```text
docs/implementation-plan.md
docs/architecture.md
docs/module-map.md
```

---

## PHASE 1

Portable foundation.

Implement:

```text
domain
configuration
CLI
filesystem paths
health API
basic frontend
containers
```

---

## PHASE 2

Persistence and state machine.

Implement:

```text
storage interfaces
SQLite adapter
job state
events
recovery
```

---

## PHASE 3

Prompt ingestion.

Implement:

```text
PromptSource
ManualPromptSource
LocalArtifactSource
PromptPiperSource
```

---

## PHASE 4

Model abstraction.

Implement:

```text
ModelClient
OpenAI-compatible adapter
MockModelClient
model roles
endpoint health
```

---

## PHASE 5

Planning.

Implement:

```text
PlanningRouter
ExecutionPlan
LocalPlanningRouter
SwitchyardPlanningRouter
MockPlanningRouter
```

---

## PHASE 6

Workspace.

Implement:

```text
workspace isolation
snapshots
file tools
repository map
path safety
```

---

## PHASE 7

Execution.

Implement:

```text
command runner
tests
timeouts
network policy
audit
```

---

## PHASE 8

Orchestration.

Implement:

```text
task graph
dependency resolver
scheduler
orchestrator model
retry policy
```

---

## PHASE 9

Coding agents.

Implement:

```text
agent sessions
context assembly
coding tools
repair loop
review loop
```

---

## PHASE 10

Hardware and runtime.

Implement:

```text
hardware abstraction
NVIDIA adapter
CPU adapter
Podman runtime
profiles
dual-GPU mapping
```

---

## PHASE 11

Complete UI.

Implement:

```text
dashboard
prompt selection
job page
models
system
settings
reports
```

---

## PHASE 12

End-to-end validation.

Run:

```text
CPU mock workflow

single-GPU configuration test

dual-GPU configuration test

PromptPiper mock integration

Switchyard mock integration

container builds

frontend build

all tests
```

---

# 56. GOLDEN PATH TEST

Test request:

```text
Create a FastAPI application.

GET /health

returns:

{
  "status": "ok"
}

Include pytest tests and README documentation.
```

Expected lifecycle:

```text
PROMPT_IMPORTED
      ↓
PLANNING
      ↓
PLAN_CREATED
      ↓
ORCHESTRATING
      ↓
EXECUTING
      ↓
VERIFYING
      ↓
COMPLETED
```

Expected project:

```text
project/
├── app/
├── tests/
├── README.md
└── pyproject.toml
```

Expected artifacts:

```text
execution_plan.json
test_results.json
run_manifest.json
agent_log.jsonl
BREACH_REPORT.md
```

---

# 57. ARCHITECTURAL TEST

Add automated architecture tests where practical.

They should detect forbidden dependencies.

For example:

```text
breach-domain
```

must never import:

```text
fastapi
sqlalchemy
docker
podman
switchyard
nvidia
openai
```

Likewise:

```text
breach-orchestration
```

should depend on model interfaces rather than provider adapters.

This rule is important.

---

# 58. DEPENDENCY DIRECTION

Dependencies should flow toward the domain.

Correct:

```text
Switchyard Adapter
       ↓
Planning Interface
       ↓
Domain
```

Incorrect:

```text
Domain
   ↓
Switchyard
```

Correct:

```text
SQLite Adapter
      ↓
Storage Interface
      ↓
Domain
```

Incorrect:

```text
Domain
   ↓
SQLAlchemy
```

---

# 59. MODULARITY TEST

Before adding a dependency, ask:

```text
Could this component be replaced without changing the domain?
```

If no, reconsider the abstraction.

Examples that should be replaceable:

```text
Switchyard
llama.cpp
vLLM
SQLite
Podman
NVIDIA
PromptPiperCode
external planning providers
```

---

# 60. SIMPLICITY RULE

Modularity does NOT mean unnecessary complexity.

Do not introduce:

```text
Kafka
Redis
RabbitMQ
Kubernetes
service mesh
distributed database
microservice framework
large agent framework
```

unless a measured requirement demands it.

BreachSDE is initially a:

```text
single-user
local-first
high-performance
AI development workstation
```

Optimize for that reality.

---

# 61. FIRST CURSOR ACTION

Do not immediately generate the whole application.

First inspect:

```text
current BreachSDE repository
PromptPiperCode
NVIDIA NeMo Switchyard
```

Then create:

```text
docs/architecture.md
docs/module-map.md
docs/implementation-plan.md
```

The module map must show:

```text
module
responsibility
public interface
dependencies
adapters
tests
implementation status
```

Then implement only:

```text
PHASE 1 — Portable Foundation
```

Stop after Phase 1 has passed its tests.

Report the result before starting Phase 2.

---

# 62. FINAL ENGINEERING PRINCIPLE

The desired result is not merely:

```text
an application that works
```

The desired result is:

```text
a portable software-development platform
whose models,
routing system,
hardware,
container runtime,
storage,
prompt source,
and infrastructure
can evolve independently
without requiring the application
to be rewritten.
```

When choosing between:

```text
quick tightly-coupled implementation
```

and:

```text
slightly more deliberate modular implementation
```

prefer the modular implementation when the abstraction has clear future value.

When choosing between:

```text
complex abstraction with no demonstrated need
```

and:

```text
simple implementation
```

prefer the simple implementation.

Build BreachSDE around stable contracts and replaceable components.

