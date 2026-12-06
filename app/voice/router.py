import time
from typing import Literal
from pydantic import BaseModel, Field
from app.voice.config import CATALOGO_COMANDOS, VOICE_WAKE_WORD
from app.voice.text_provider import interpretar_texto_gemini, interpretar_texto_groq
from app.voice.validator import validar_propuesta_segura
import asyncio
from collections import defaultdict, deque


from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile

from app.services.auth_service import get_current_actor
from app.voice.config import (
    ALLOWED_AUDIO_MIMES,
    CATALOGO_COMANDOS,
    VOICE_MAX_AUDIO_BYTES,
    VOICE_MAX_DURATION_SEC,
    VOICE_PROVIDER_TIMEOUT_SEC,
    VOICE_RATE_LIMIT_PER_MIN,
    VOICE_WAKE_WORD,
)
from app.voice.providers.base import (
    ProviderConfigError,
    ProviderExecutionError,
    ProviderQuotaError,
    VoiceAIProvider,
)
from app.voice.providers.gemini_provider import GeminiVoiceProvider
from app.voice.providers.groq_provider import GroqVoiceProvider
from app.voice.schemas import VoiceInterpretResponse
from app.voice.validator import validar_propuesta_segura

router = APIRouter(prefix="/api/voice", tags=["6. Voz IA (Auxiliar)"])

# Rate limit en memoria por actor (sin almacenar audio ni tocar RDS)
_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


def _check_rate_limit(actor: dict) -> None:
    actor_key = f"{actor.get('rol')}:{actor.get('id_usuario') or actor.get('jti', 'anon')}"
    now = time.monotonic()
    bucket = _rate_buckets[actor_key]
    while bucket and (now - bucket[0]) > 60.0:
        bucket.popleft()
    if len(bucket) >= VOICE_RATE_LIMIT_PER_MIN:
        raise HTTPException(
            status_code=429,
            detail=f"Límite de {VOICE_RATE_LIMIT_PER_MIN} interpretaciones por minuto alcanzado. Intenta en unos segundos.",
        )
    bucket.append(now)


def _clean_mime(content_type: str | None) -> str:
    return (content_type or "").split(";")[0].strip().lower()


def _build_provider(provider_name: Literal["gemini", "groq"]) -> VoiceAIProvider:
    if provider_name == "gemini":
        return GeminiVoiceProvider()
    if provider_name == "groq":
        return GroqVoiceProvider()
    raise HTTPException(status_code=400, detail="Proveedor IA no soportado. Usa 'gemini' o 'groq'.")


@router.post("/interpret", response_model=VoiceInterpretResponse)
async def interpret_voice_command(
    audio: UploadFile = File(..., description="Grabación de voz (máx. 8 s y 2 MB)"),
    provider: Literal["gemini", "groq"] = Form(default="gemini"),
    duration_sec: float = Form(default=0.0),
    actor: dict = Depends(get_current_actor),
):
    """
    Servicio auxiliar de interpretación de voz por IA.
    Devuelve una propuesta validada; NUNCA ejecuta movimientos ni modifica RDS.
    """
    _check_rate_limit(actor)

    if duration_sec > VOICE_MAX_DURATION_SEC + 0.5:
        raise HTTPException(
            status_code=400,
            detail=f"El audio excede la duración máxima permitida ({int(VOICE_MAX_DURATION_SEC)} s).",
        )

    mime_type = _clean_mime(audio.content_type)
    if mime_type not in ALLOWED_AUDIO_MIMES:
        raise HTTPException(
            status_code=415,
            detail=f"Formato de audio no compatible ({mime_type or 'desconocido'}).",
        )

    # Leemos máximo VOICE_MAX_AUDIO_BYTES + 1 para rechazar archivos grandes sin saturar RAM
    audio_bytes = await audio.read(VOICE_MAX_AUDIO_BYTES + 1)
    await audio.close()

    if not audio_bytes:
        raise HTTPException(status_code=400, detail="El archivo de audio está vacío.")
    if len(audio_bytes) > VOICE_MAX_AUDIO_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"El audio supera el límite máximo de {VOICE_MAX_AUDIO_BYTES // (1024 * 1024)} MB.",
        )

    try:
        ai_provider = _build_provider(provider)
    except ProviderConfigError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    t0 = time.perf_counter()
    try:
        raw_proposal = await asyncio.wait_for(
            asyncio.to_thread(
                ai_provider.interpret_audio,
                audio_bytes,
                mime_type,
                audio.filename or "comando.webm",
            ),
            timeout=VOICE_PROVIDER_TIMEOUT_SEC,
        )
    except asyncio.TimeoutError as exc:
        raise HTTPException(
            status_code=504,
            detail="Tiempo de espera agotado al consultar el proveedor de IA.",
        ) from exc
    except ProviderQuotaError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except ProviderExecutionError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    latencia_ms = int((time.perf_counter() - t0) * 1000)

    valido, codigo, duracion_ms, motivo, wake_ok = validar_propuesta_segura(
        raw_proposal,
        wake_word=VOICE_WAKE_WORD,
    )

    return VoiceInterpretResponse(
        valido=valido,
        transcripcion=raw_proposal.transcripcion.strip(),
        codigo=codigo,
        comando_nombre=CATALOGO_COMANDOS.get(codigo) if codigo is not None else None,
        duracion_ms=duracion_ms,
        motivo=motivo,
        wake_word_esperada=VOICE_WAKE_WORD,
        wake_word_detectada=wake_ok,
        proveedor=provider,
        modelo=ai_provider.model_label,
        latencia_ms=latencia_ms,
        ejecutado=False,
    )

class VoiceTextRequest(BaseModel):
    texto: str = Field(..., min_length=1, max_length=300)
    provider: Literal["gemini", "groq"] = "gemini"


@router.post("/interpret-text")
def interpret_voice_text(
    payload: VoiceTextRequest,
    actor=Depends(get_current_actor),
):
    t0 = time.perf_counter()
    try:
        if payload.provider == "groq":
            raw = interpretar_texto_groq(payload.texto)
        else:
            raw = interpretar_texto_gemini(payload.texto)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Error al consultar {payload.provider.capitalize()}: {exc}",
        ) from exc

    valido, codigo, duracion_ms, motivo, wake_ok = validar_propuesta_segura(
        raw, wake_word=VOICE_WAKE_WORD
    )
    latencia_ms = int((time.perf_counter() - t0) * 1000)

    return {
        "valido": valido,
        "transcripcion": raw.transcripcion or payload.texto,
        "codigo": codigo,
        "comando_nombre": CATALOGO_COMANDOS.get(codigo) if codigo else None,
        "duracion_ms": duracion_ms,
        "motivo": motivo,
        "wake_word_esperada": VOICE_WAKE_WORD,
        "wake_word_detectada": wake_ok,
        "proveedor": payload.provider,
        "latencia_ms": latencia_ms,
        "ejecutado": False,
    }