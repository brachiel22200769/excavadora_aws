from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.voice.config import (
    CATALOGO_COMANDOS,
    MIN_SIMULATED_DURATION_MS,
    MAX_SIMULATED_DURATION_MS,
)


class AIProposalRaw(BaseModel):
    """Contrato estricto que debe cumplir el JSON generado por el proveedor de IA."""
    model_config = ConfigDict(extra="forbid")

    valido: bool
    transcripcion: str = Field(default="", max_length=400)
    codigo: Optional[int] = None
    duracion_ms: Optional[int] = None
    motivo: str = Field(default="", max_length=240)

    @field_validator("codigo")
    @classmethod
    def validar_codigo_catalogo(cls, v: Optional[int]) -> Optional[int]:
        if v is not None and v not in CATALOGO_COMANDOS:
            raise ValueError(f"Código {v} fuera del catálogo permitido (1..13).")
        return v

    @field_validator("duracion_ms")
    @classmethod
    def validar_duracion(cls, v: Optional[int]) -> Optional[int]:
        if v is None:
            return None
        if v == 0:
            return 0
        if v < MIN_SIMULATED_DURATION_MS or v > MAX_SIMULATED_DURATION_MS:
            raise ValueError(
                f"duracion_ms ({v}) fuera del rango permitido "
                f"({MIN_SIMULATED_DURATION_MS}..{MAX_SIMULATED_DURATION_MS})."
            )
        return v


class VoiceInterpretResponse(BaseModel):
    """Respuesta final del endpoint auxiliar POST /api/voice/interpret (solo propuesta)."""
    model_config = ConfigDict(extra="forbid")

    valido: bool
    transcripcion: str
    codigo: Optional[int] = None
    comando_nombre: Optional[str] = None
    duracion_ms: Optional[int] = None
    motivo: str
    wake_word_esperada: str
    wake_word_detectada: bool
    proveedor: Literal["gemini", "groq"]
    modelo: str
    latencia_ms: int
    ejecutado: bool = False  # Garantía explícita: la IA propone, nunca ejecuta