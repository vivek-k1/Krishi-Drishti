"""Anthropic Messages API for Claude 5.5. Sampling parameters from older models are not sent."""

from __future__ import annotations

import json
import os
from typing import Any

import httpx

from .prompts import REGIONAL_SYSTEM_PROMPT

HAIKU = "claude-haiku-5-5"
SONNET = "claude-sonnet-5-5"
API_URL = "https://api.anthropic.com/v1/messages"
FORBIDDEN_FIELDS = ("temperature", "top_p", "top_k", "budget_tokens")

USD_PER_MTOK = {
    HAIKU: {"input": 0.10, "output": 0.50},
    SONNET: {"input": 2.00, "output": 10.00},
}
INR_PER_USD = 84.0

SHC_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "ph": {"type": "number"},
        "ec": {"type": "number"},
        "oc": {"type": "number"},
        "n": {"type": "number"},
        "p": {"type": "number"},
        "k": {"type": "number"},
        "s": {"type": "number"},
        "zn": {"type": "number"},
        "b": {"type": "number"},
        "fe": {"type": "number"},
        "mn": {"type": "number"},
        "cu": {"type": "number"},
    },
    "required": ["ph", "ec", "oc", "n", "p", "k", "s", "zn", "b", "fe", "mn", "cu"],
}

LEAF_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "pattern": {"type": "string"},
        "confidence": {"type": "string", "enum": ["low", "medium"]},
        "next_step": {"type": "string"},
    },
    "required": ["pattern", "confidence", "next_step"],
}

ROUTE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "intent": {
            "type": "string",
            "enum": ["fertilizer", "weather", "contingency", "harvest", "pest", "irrigation", "general"],
        },
        "lexicon": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {"term": {"type": "string"}, "canonical": {"type": "string"}},
                "required": ["term", "canonical"],
            },
        },
    },
    "required": ["intent", "lexicon"],
}

REPLY_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {"reply": {"type": "string"}},
    "required": ["reply"],
}

PLAUSIBLE = {
    "ph": (3.5, 10.5),
    "ec": (0.0, 8.0),
    "oc": (0.0, 5.0),
    "n": (20.0, 1200.0),
    "p": (0.5, 200.0),
    "k": (10.0, 1200.0),
    "s": (0.0, 80.0),
    "zn": (0.0, 40.0),
    "b": (0.0, 10.0),
    "fe": (0.0, 200.0),
    "mn": (0.0, 100.0),
    "cu": (0.0, 40.0),
}


def demo_mock_enabled() -> bool:
    flag = os.getenv("DEMO_MOCK_AI", "true").strip().lower()
    if flag in {"1", "true", "yes"}:
        return True
    return not os.getenv("ANTHROPIC_API_KEY")


def build_message_payload(
    *,
    model: str,
    user_content: list[dict] | str,
    schema: dict,
    effort: str,
    thinking: str,
    max_tokens: int = 2048,
) -> dict:
    if isinstance(user_content, str):
        messages = [{"role": "user", "content": user_content}]
    else:
        messages = [{"role": "user", "content": user_content}]
    payload = {
        "model": model,
        "max_tokens": max_tokens,
        "thinking": {"type": thinking},
        "output_config": {"effort": effort, "format": {"type": "json_schema", "schema": schema}},
        "system": [
            {
                "type": "text",
                "text": REGIONAL_SYSTEM_PROMPT,
                "cache_control": {"type": "ephemeral", "ttl": "1h"},
            }
        ],
        "messages": messages,
    }
    for field in FORBIDDEN_FIELDS:
        payload.pop(field, None)
    return payload


def inr_cost(model: str, usage: dict) -> dict:
    price = USD_PER_MTOK.get(model, USD_PER_MTOK[HAIKU])
    input_tokens = int(usage.get("input_tokens") or 0)
    output_tokens = int(usage.get("output_tokens") or 0)
    cache_read = int(usage.get("cache_read_input_tokens") or 0)
    cache_write = int(usage.get("cache_creation_input_tokens") or 0)
    usd = (
        input_tokens * price["input"]
        + cache_read * price["input"] * 0.1
        + cache_write * price["input"] * 2.0
        + output_tokens * price["output"]
    ) / 1_000_000
    denom = input_tokens + cache_read
    hit = (cache_read / denom) if denom else 0.0
    return {
        "model": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cache_read_input_tokens": cache_read,
        "cache_creation_input_tokens": cache_write,
        "cache_hit_rate": round(hit, 4),
        "usd": round(usd, 6),
        "inr": round(usd * INR_PER_USD, 4),
    }


def parse_message(response: dict) -> dict:
    stop = response.get("stop_reason")
    if stop not in {"end_turn", "stop_sequence"}:
        raise RuntimeError(f"Claude stopped before a usable reply ({stop})")
    texts = [block.get("text", "") for block in response.get("content") or [] if block.get("type") == "text"]
    if not texts:
        raise RuntimeError("Claude returned no text block to parse")
    parsed = json.loads(texts[-1])
    return {"stop_reason": stop, "parsed_output": parsed, "usage": response.get("usage") or {}}


def create_message(payload: dict) -> dict:
    api_key = os.getenv("ANTHROPIC_API_KEY", "")
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY is not set")
    with httpx.Client(timeout=20.0) as client:
        response = client.post(
            API_URL,
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json=payload,
        )
        response.raise_for_status()
        return response.json()


def validate_shc(parsed: dict) -> dict:
    clean = {}
    rejected = []
    for key, (low, high) in PLAUSIBLE.items():
        value = parsed.get(key)
        try:
            number = float(value)
        except (TypeError, ValueError):
            rejected.append(key)
            continue
        if low <= number <= high:
            clean[key] = round(number, 3)
        else:
            rejected.append(key)
    return {"values": clean, "rejected": rejected, "complete": not rejected and len(clean) == 12}
