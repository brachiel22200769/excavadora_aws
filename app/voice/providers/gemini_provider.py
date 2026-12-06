import json
from google import genai
from google.genai import types
from pydantic import ValidationError

from app.voice.config import GEMINI_API_KEY, GEMINI_MODEL, SYSTEM_PROMPT
from app.voice.schemas import AIProposalRaw
from app.voice.providers.base import (
    VoiceAIProvider,
    ProviderConfigError,
    ProviderQuotaError,
    ProviderExecutionError,
)


class GeminiVoiceProvider(VoiceAIProvider):
    name = "gemini"

    def __init__(self, api_key: str = GEMINI_API_KEY, model: str = GEMINI_MODEL):
        if not api_key:
            raise ProviderConfigError("GEMINI_API_KEY no está configurada en el archivo .env del servidor.")
        self.client = genai.Client(api_key=api_key)
        self.model_label = model

    def interpret_audio(self, audio_bytes: bytes, mime_type: str, filename: str) -> AIProposalRaw:
        try:
            audio_part = types.Part.from_bytes(data=audio_bytes, mime_type=mime_type)
            response = self.client.models.generate_content(
                model=self.model_label,
                contents=[
                    SYSTEM_PROMPT,
                    "Analiza el siguiente audio en español y devuelve el JSON estricto solicitado:",
                    audio_part,
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    temperature=0.0,
                ),
            )
            raw_text = (response.text or "").strip()
            if not raw_text:
                raise ProviderExecutionError("Gemini devolvió una respuesta vacía.")
            data = json.loads(raw_text)
            return AIProposalRaw.model_validate(data)
        except ValidationError as exc:
            raise ProviderExecutionError(f"JSON de Gemini fuera de contrato: {exc.errors()[0]['msg']}") from exc
        except json.JSONDecodeError as exc:
            raise ProviderExecutionError("Gemini no devolvió JSON válido.") from exc
        except Exception as exc:
            msg = str(exc)
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg or "quota" in msg.lower():
                raise ProviderQuotaError(
                    "Cuota gratuita de Gemini alcanzada (HTTP 429). Espera unos segundos o cambia a Groq sin activar facturación."
                ) from exc
            raise ProviderExecutionError(f"Error al consultar Gemini: {msg}") from exc