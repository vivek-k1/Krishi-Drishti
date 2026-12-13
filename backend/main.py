"""KrishiDrishti API. Agronomic routes call the engines; Claude only reads and phrases."""

from __future__ import annotations

import io
import json
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image
from pydantic import BaseModel, ConfigDict

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
load_dotenv(Path(__file__).resolve().parent / ".env")

from ai.claude_client import (  # noqa: E402
    SONNET,
    LEAF_SCHEMA,
    SHC_SCHEMA,
    build_message_payload,
    create_message,
    demo_mock_enabled,
    parse_message,
    validate_shc,
)
from ai.mcp_server import call_tool, tool_manifest  # noqa: E402
from ai.orchestrator import answer, record_usage, telemetry_snapshot  # noqa: E402
from ai.sarvam_speech import sarvam_configured, synthesize, transcribe  # noqa: E402
from engines.cibrc_pest_engine import verify_cibrc_chemical  # noqa: E402
from engines.fertilizer_stcr_engine import sample_dhanbad_shc  # noqa: E402
from services.economics import economics_chart  # noqa: E402
from services.simulation import build_simulation, default_plot  # noqa: E402

app = FastAPI(title="KrishiDrishti", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class SimulateIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str | None = None
    lat: float | None = None
    lon: float | None = None
    onset_delay_weeks: float | None = None
    early_withdrawal: bool | None = None
    storm_probability: float | None = None
    soil_ph: float | None = None
    toposequence: str | None = None
    area_value: float | None = None
    area_unit: str | None = None
    laggi: str | None = None
    region: str | None = None
    awd: bool | None = None
    shc: dict | None = None
    sowing_date: str | None = None
    crop_override: str | None = None
    mandi_price_per_qtl: float | None = None


class CopilotIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str
    language: str = "hi"
    plot: dict | None = None


class ChemicalIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: str
    crop: str = "rice"
    state: str = "Jharkhand"
    basmati: bool = False


class EconomicsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    voice_chars: int = 350
    cdn_cache: float = 0


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "demo_mock_ai": demo_mock_enabled(), "sarvam": sarvam_configured()}


@app.get("/api/bootstrap")
def bootstrap() -> dict:
    return build_simulation(default_plot())


@app.post("/api/simulate")
def simulate(body: SimulateIn) -> dict:
    return build_simulation(body.model_dump())


@app.post("/api/economics")
def economics(body: EconomicsIn) -> dict:
    return economics_chart(body.voice_chars, body.cdn_cache)


@app.post("/api/cibrc/verify")
def cibrc(body: ChemicalIn) -> dict:
    return verify_cibrc_chemical(body.query, crop=body.crop, state=body.state, basmati=body.basmati)


@app.get("/api/telemetry")
def telemetry() -> dict:
    return telemetry_snapshot()


@app.post("/api/copilot")
def copilot(body: CopilotIn) -> dict:
    return answer(body.text, body.plot, body.language)


@app.post("/api/voice/query")
async def voice_query(
    file: UploadFile | None = File(default=None),
    text: str | None = Form(default=None),
    language: str = Form(default="hi"),
    plot: str = Form(default="{}"),
) -> dict:
    transcript = text or ""
    asr = "text"
    if file is not None:
        audio = await file.read()
        if sarvam_configured() and audio:
            try:
                transcript = transcribe(audio, file.filename or "query.webm")
                asr = "saaras:v4"
            except Exception as exc:
                asr = f"sarvam_error:{type(exc).__name__}"
                transcript = transcript or ""
        elif not transcript:
            asr = "sarvam_unconfigured"
    try:
        plot_data = json.loads(plot) if plot else {}
    except json.JSONDecodeError:
        plot_data = {}
    if not transcript:
        return {
            "asr": asr,
            "transcript": "",
            "lexicon": [],
            "tool_calls": [],
            "reply": "Awaz clear nahi thi. Text se sawal likhein." if language.startswith("hi") else "No speech recognized. Type the question.",
            "audio_base64": None,
            "telemetry": telemetry_snapshot(),
        }
    result = answer(transcript, plot_data, language)
    audio_b64 = None
    if sarvam_configured():
        try:
            audio_b64 = synthesize(result["reply"], language)
        except Exception:
            audio_b64 = None
    result["asr"] = asr
    result["audio_base64"] = audio_b64
    result["tts"] = "bulbul:v4-flash" if audio_b64 else None
    return result


def _prepare_image(raw: bytes, kind: str) -> tuple[bytes, str]:
    image = Image.open(io.BytesIO(raw))
    image = image.convert("RGB")
    if kind == "leaf":
        image.thumbnail((1280, 1280))
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=85)
    return buffer.getvalue(), "image/jpeg"


@app.post("/api/shc/parse")
async def parse_shc(file: UploadFile | None = File(default=None), kind: str = Form(default="shc")) -> dict:
    if kind == "leaf":
        return await _parse_leaf(file)
    if file is None or demo_mock_enabled():
        sample = sample_dhanban_or_sample()
        return {"source": "sample_dhanbad_baid" if file is None or demo_mock_enabled() else "claude", "shc": sample, "rejected": [], "note": "Demo path returns the worked Dhanbad Baid card." if demo_mock_enabled() or file is None else ""}
    raw = await file.read()
    prepared, media = _prepare_image(raw, kind if kind == "leaf" else "shc")
    import base64

    payload = build_message_payload(
        model=SONNET,
        user_content=[
            {
                "type": "image",
                "source": {"type": "base64", "media_type": media, "data": base64.b64encode(prepared).decode("ascii")},
            },
            {
                "type": "text",
                "text": "Extract the Soil Health Card. Return only the twelve numeric parameters. Use kg/ha for N, P and K, and mg/kg for S, Zn, B, Fe, Mn and Cu. Do not guess a missing cell.",
            },
        ],
        schema=SHC_SCHEMA,
        effort="medium",
        thinking="adaptive",
        max_tokens=2048,
    )
    try:
        raw_message = create_message(payload)
        parsed = parse_message(raw_message)
    except Exception as exc:
        return {"source": "fallback_sample", "shc": sample_dhanbad_shc(), "rejected": [], "error": type(exc).__name__}
    record_usage(SONNET, parsed["usage"])
    checked = validate_shc(parsed["parsed_output"])
    if not checked["complete"]:
        return {"source": "claude-sonnet-5-5", "shc": checked["values"], "rejected": checked["rejected"], "stop_reason": parsed["stop_reason"]}
    values = dict(sample_dhanbad_shc())
    values.update(checked["values"])
    values["source"] = "shc_ocr"
    return {"source": "claude-sonnet-5-5", "shc": values, "rejected": [], "stop_reason": parsed["stop_reason"], "telemetry": telemetry_snapshot()}


async def _parse_leaf(file: UploadFile | None) -> dict:
    honest = {
        "kind": "leaf",
        "source": "received_not_diagnosed",
        "finding": "Photo received and downscaled to 1280 px. No disease name is returned unless Claude reads the frame. This is not a diagnosis.",
        "finding_hi": "फोटो मिल गई और 1280 px तक छोटी की गई। क्लाउड के बिना कोई रोग नाम नहीं दिया जाता।",
    }
    if file is None:
        return {"kind": "leaf", "source": "none", "finding": "No leaf photo was attached.", "finding_hi": "पत्ती की फोटो नहीं मिली।"}
    raw = await file.read()
    prepared, media = _prepare_image(raw, "leaf")
    honest["bytes"] = len(prepared)
    if demo_mock_enabled():
        return honest
    import base64

    payload = build_message_payload(
        model=SONNET,
        user_content=[
            {"type": "image", "source": {"type": "base64", "media_type": media, "data": base64.b64encode(prepared).decode("ascii")}},
            {
                "type": "text",
                "text": "Describe only the visible leaf pattern in one sentence. Do not name a dose, a banned molecule, or a product. next_step must stay under 240 characters and must start with a cultural or scouting action.",
            },
        ],
        schema=LEAF_SCHEMA,
        effort="low",
        thinking="between_tools",
        max_tokens=512,
    )
    try:
        raw_message = create_message(payload)
        parsed = parse_message(raw_message)
    except Exception as exc:
        honest["error"] = type(exc).__name__
        return honest
    record_usage(SONNET, parsed["usage"])
    out = parsed.get("parsed_output") or {}
    step = str(out.get("next_step") or "")[:240]
    return {
        "kind": "leaf",
        "source": "claude-sonnet-5-5",
        "bytes": len(prepared),
        "finding": out.get("pattern") or honest["finding"],
        "finding_hi": honest["finding_hi"],
        "confidence": out.get("confidence"),
        "next_step": step,
        "stop_reason": parsed["stop_reason"],
        "telemetry": telemetry_snapshot(),
    }


def sample_dhanban_or_sample() -> dict:
    return sample_dhanbad_shc()


@app.post("/mcp")
def mcp_endpoint(body: dict) -> dict:
    method = body.get("method")
    request_id = body.get("id")
    if method in {"initialize", "tools/list"}:
        return {"jsonrpc": "2.0", "id": request_id, "result": {"tools": tool_manifest(), "server": "KrishiDrishti"}}
    if method == "tools/call":
        params = body.get("params") or {}
        try:
            output = call_tool(params.get("name"), params.get("arguments") or {})
        except (KeyError, ValueError) as exc:
            return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32602, "message": str(exc)}}
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {"content": [{"type": "text", "text": json.dumps(output)}], "isError": False},
        }
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": -32601, "message": "method not found"}}
