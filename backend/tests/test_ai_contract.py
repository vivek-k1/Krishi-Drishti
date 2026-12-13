"""Language and tool-contract checks. These do not call Anthropic."""

from ai.claude_client import FORBIDDEN_FIELDS, HAIKU, build_message_payload, demo_mock_enabled
from ai.mcp_server import TOOL_SCHEMAS, call_tool, server
from ai.orchestrator import answer
from ai.prompts import REGIONAL_SYSTEM_PROMPT


def test_prompt_is_long_enough_to_cache():
    assert len(REGIONAL_SYSTEM_PROMPT) > 2500


def test_claude_payload_omits_removed_sampling_fields(monkeypatch):
    monkeypatch.setenv("DEMO_MOCK_AI", "true")
    payload = build_message_payload(
        model=HAIKU,
        user_content="Tanr khet",
        schema={"type": "object", "additionalProperties": False, "properties": {"intent": {"type": "string"}}, "required": ["intent"]},
        effort="low",
        thinking="between_tools",
    )
    for field in FORBIDDEN_FIELDS:
        assert field not in payload
    assert payload["thinking"] == {"type": "between_tools"}
    assert payload["output_config"]["effort"] == "low"
    assert payload["system"][0]["cache_control"] == {"type": "ephemeral", "ttl": "1h"}
    assert demo_mock_enabled() is True


def test_mcp_schemas_reject_extra_fields():
    assert len(TOOL_SCHEMAS) == 8
    assert len(server._tool_manager.list_tools()) == 8
    for schema in TOOL_SCHEMAS.values():
        assert schema["additionalProperties"] is False
    try:
        call_tool("evaluate_harvest_ev", {"storm_probability": 0.8, "invented": 1})
    except ValueError as exc:
        assert "invented" in str(exc)
    else:
        raise AssertionError("extra field was accepted")


def test_vernacular_reply_stays_under_350(monkeypatch):
    monkeypatch.setenv("DEMO_MOCK_AI", "true")
    result = answer("Baid khet mein DAP ya SSP dalein?", language="hi")
    assert result["within_350"] is True
    assert len(result["reply"]) <= 350
    assert result["tool_calls"][0]["name"] == "compute_stcr_fertilizer"
    assert result["tool_calls"][0]["output"]["dap_total_inr"] == 4028
    assert "4028" in result["reply"]
