"""Shared client configuration for the campus-hosted analysis model."""

import os
import re
from pathlib import Path

import httpx
from openai import OpenAI

CAMPUS_DS_V4_PRO_BASE_URL = (
    "https://o8kjqm58o8ogcm5ek8aggddkb5ggk8dp.openapi-sj.sii.edu.cn/v1"
)
CAMPUS_DS_V4_PRO_MODEL = "ds-v4-pro"


def _load_env_file(path: Path) -> dict[str, str]:
    """Read simple KEY=value and key: "value" entries."""
    if not path.exists():
        return {}

    cfg: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        match = re.match(r"^(\w+)\s*(?:=|:)\s*[\"']?(.+?)[\"']?\s*$", line)
        if match:
            cfg[match.group(1)] = match.group(2)
    return cfg


def load_analysis_config(env_path: Path) -> dict[str, str]:
    cfg = _load_env_file(env_path)
    api_key = os.environ.get("INF_API_KEY") or cfg.get("INF_API_KEY")
    if not api_key or api_key.startswith("<"):
        raise RuntimeError(
            "Missing campus API key. Set INF_API_KEY in the environment or .env."
        )

    return {
        "api_key": api_key,
        "base_url": (
            os.environ.get("ANALYSIS_BASE_URL")
            or cfg.get("ANALYSIS_BASE_URL")
            or CAMPUS_DS_V4_PRO_BASE_URL
        ).rstrip("/"),
        "model": (
            os.environ.get("ANALYSIS_MODEL")
            or cfg.get("ANALYSIS_MODEL")
            or CAMPUS_DS_V4_PRO_MODEL
        ),
    }


def make_analysis_client(cfg: dict[str, str]) -> OpenAI:
    # Campus endpoints must be reached directly; the local HTTP proxy breaks TLS.
    http_client = httpx.Client(timeout=300.0, trust_env=False)
    return OpenAI(
        api_key=cfg["api_key"],
        base_url=cfg["base_url"],
        timeout=300.0,
        http_client=http_client,
    )


def campus_thinking_body() -> dict:
    return {"chat_template_kwargs": {"thinking": True}}
