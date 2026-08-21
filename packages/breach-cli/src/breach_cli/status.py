from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path

from breach_config import load_app_config


def cmd_status(repo: Path) -> int:
    config = load_app_config(repo_root=repo)
    url = f"http://{config.api_host}:{config.api_port}/health"
    request = urllib.request.Request(url, method="GET")  # noqa: S310 — local health URL
    try:
        with urllib.request.urlopen(request, timeout=2) as response:  # noqa: S310
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as exc:
        print(f"unreachable {url}: {exc}")
        return 1
    print(json.dumps(body, indent=2, sort_keys=True))
    return 0
