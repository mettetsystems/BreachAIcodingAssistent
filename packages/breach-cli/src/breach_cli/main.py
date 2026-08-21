from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from breach_cli.build import cmd_build
from breach_cli.inspect import cmd_config, cmd_doctor, cmd_models
from breach_cli.repo import RepoNotFoundError, require_repo_root
from breach_cli.run import cmd_run, cmd_stop
from breach_cli.status import cmd_status
from breach_cli.testcmd import cmd_test


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="breach", description="BreachSDE portable CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Check local prerequisites without requiring a GPU")
    sub.add_parser("build", help="Install Python packages and build the web app")
    sub.add_parser("test", help="Run lint, typecheck, unit tests, and frontend checks")
    run_parser = sub.add_parser("run", help="Start the API")
    run_parser.add_argument(
        "--compose",
        action="store_true",
        help="Start api+web with Podman compose",
    )
    stop_parser = sub.add_parser("stop", help="Stop the API")
    stop_parser.add_argument("--compose", action="store_true", help="Stop compose stack")
    sub.add_parser("status", help="GET /health")
    sub.add_parser("models", help="Show configured model endpoints")
    sub.add_parser("config", help="Show resolved configuration")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    try:
        repo = require_repo_root()
    except RepoNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    command = args.command
    if command == "doctor":
        return cmd_doctor(repo)
    if command == "build":
        return cmd_build(repo)
    if command == "test":
        return cmd_test(repo)
    if command == "run":
        return cmd_run(repo, compose=args.compose)
    if command == "stop":
        return cmd_stop(repo, compose=args.compose)
    if command == "status":
        return cmd_status(repo)
    if command == "models":
        return cmd_models(repo)
    if command == "config":
        return cmd_config(repo)
    parser.error(f"unknown command {command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
