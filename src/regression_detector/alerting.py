"""Alertas a Slack vía incoming webhook (sin dependencias extra)."""

from __future__ import annotations

import json
import urllib.request

from .evaluator import RunMetrics
from .regression import Finding


def build_slack_payload(current: RunMetrics, findings: list[Finding]) -> dict:
    header = (
        f":rotating_light: Regresión detectada en `{current.prompt_id}` "
        f"v{current.prompt_version} ({current.model})"
    )
    detail = "\n".join(
        f"{'[FAIL]' if f.severity == 'fail' else '[WARN]'} *{f.rule}*: {f.message}"
        for f in findings
    )
    return {"text": f"{header}\n{detail}"}


def send_slack(webhook_url: str, payload: dict, timeout: float = 10.0) -> int:
    if not webhook_url.startswith("https://"):
        raise ValueError("SLACK_WEBHOOK_URL debe ser https://")
    request = urllib.request.Request(  # noqa: S310 — esquema validado arriba
        webhook_url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 — esquema validado arriba
        return response.status
