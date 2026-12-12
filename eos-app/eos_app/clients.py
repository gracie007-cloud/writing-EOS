"""Requests to the providers that serve chat completions: Concentrate AI, OpenRouter and Featherless AI, all
OpenAI-compatible (requirements §6.9; endpoints in routing.yaml, checked against each provider's docs 2026-11-25).
One component's call can go to Concentrate AI's Responses API instead, for its built-in web search (D39).

`build_request` gives the exact request one call would send: the URL, the headers and the body. The key is never
read into it: the header names the .env variable that holds the key (`Bearer ${OPENROUTER_API_KEY}`), so a request
preview, a run record or a log can show the request whole. Nothing here opens a connection; sending is the live
run's job (eos_app/live.py), which reads the key only at the moment of sending and refuses to run without a
spending cap (fixes plan, decision 6).
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

ROUTING_PATH = Path(__file__).resolve().parent.parent / "config" / "routing.yaml"


@dataclass(frozen=True)
class Endpoint:
    route: str
    url: str | None
    key_env: str
    api: str = "chat"          # chat (chat completions) or responses (Concentrate AI's Responses API)


def load_endpoints(path=ROUTING_PATH) -> dict:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")).get("endpoints") or {}
    return {r: Endpoint(r, e.get("url"), e["key_env"], e.get("api", "chat")) for r, e in raw.items()}


@lru_cache(maxsize=None)
def _model_settings(path=ROUTING_PATH) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")).get("model_settings") or {}


def load_model_settings(path=ROUTING_PATH) -> dict:
    """Extra body fields per Provider Model ID (routing.yaml, model_settings), such as a thinking level."""
    return dict(_model_settings(path))


@lru_cache(maxsize=None)
def _component_settings(path=ROUTING_PATH) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8")).get("component_settings") or {}


def load_component_settings(path=ROUTING_PATH) -> dict:
    """One component's settings for one model (routing.yaml, component_settings): step → model ID → settings."""
    return {str(k): v for k, v in _component_settings(path).items()}


def build_request(endpoint: Endpoint | None, route: str, model_id: str, prompt: str, temperature: float,
                  max_tokens: int, settings: dict | None = None, step: str | None = None) -> dict:
    """The request for one call. `problem` says why it could not be sent as it stands, or is None. The model's
    own settings from routing.yaml (model_settings) are added to the body. With `step`, that component's settings
    for the model (component_settings) apply: another endpoint, such as Concentrate AI's Responses API for its
    built-in web search, and fields such as `tools`."""
    own = dict(load_component_settings().get(str(step), {}).get(model_id, {})) if step is not None else {}
    if "endpoint" in own:
        endpoint = load_endpoints().get(own.pop("endpoint"))
    problem = None
    if endpoint is None:
        problem = f"no endpoint is configured for the route {route!r} (routing.yaml, endpoints)"
    elif not endpoint.url:
        problem = f"the {route} endpoint has no URL yet (routing.yaml, endpoints)"
    key_env = endpoint.key_env if endpoint else f"{route.upper()}_API_KEY"
    extra = dict((load_model_settings() if settings is None else settings).get(model_id, {}))
    if endpoint is not None and endpoint.api == "responses":     # input and max_output_tokens; reasoning as an object
        body = {"model": model_id, "input": [{"role": "user", "content": prompt}],
                "temperature": temperature, "max_output_tokens": max_tokens}
        if "reasoning_effort" in extra:
            body["reasoning"] = {"effort": extra.pop("reasoning_effort")}
    else:
        body = {"model": model_id, "messages": [{"role": "user", "content": prompt}],
                "temperature": temperature, "max_tokens": max_tokens}
    body.update(extra)
    body.update(own)
    return {"url": endpoint.url if endpoint else None,
            "headers": {"Authorization": f"Bearer ${{{key_env}}}", "Content-Type": "application/json"},
            "body": body,
            "problem": problem}
