import json
from groq import Groq
from pydantic import ValidationError

from app.voice.config import (
    GROQ_API_KEY,
    GROQ_WHISPER_MODEL,
    GROQ_CHAT_MODEL,
    SYSTEM_PROMPT,
)
from app.voice.schemas import AIProposalRaw
from app.voice.providers.base import (
    VoiceAIProvider,
    ProviderConfigError,
    ProviderQuotaError,
    ProviderExecutionError,
)


class GroqVoiceProvider(VoiceAIProvider):
    name = "groq"

    def __init__(
        self,
        api_key: str = GROQ_API_KEY,
        whisper_model: str = GROQ_WHISPER_MODEL,
        chat_model: str = GROQ_CHAT_MODEL,
    ):
        if not api_key:
            raise ProviderConfigError("GROQ_API_KEY no está configurada en el archivo .env del servidor.")
        self.client = Groq(api_key=api_key)
        self.whisper_model = whisper_model
        self.chat_model = chat_model
        self.model_label = f"{whisper_model} + {chat_model}"

    def interpret_audio(self, audio_bytes: bytes, mime_type: str, filename: str) -> AIProposalRaw:
        try:
            transcription_resp = self.client.audio.transcriptions.create(
                file=(filename, audio_bytes, mime_type),
                model=self.whisper_model,
                language="es",
                response_format="json",
            )
            texto = (getattr(transcription_resp, "text", "") or "").strip()
            if not texto:
                return AIProposalRaw(
                    valido=False,
                    transcripcion="",
                    codigo=None,
                    duracion_ms=None,
                    motivo="No se detectó voz en el audio.",
                )

            completion = self.client.chat.completions.create(
                model=self.chat_model,
                temperature=0.0,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": f'Transcripción del usuario: "{texto}". Devuelve el JSON estricto.',
                    },
                ],
            )
            raw_json = (completion.choices[0].message.content or "").strip()
            data = json.loads(raw_json)
            if not data.get("transcripcion"):
                data["transcripcion"] = texto
            return AIProposalRaw.model_validate(data)
        except ValidationError as exc:
            raise ProviderExecutionError(f"JSON de Groq fuera de contrato: {exc.errors()[0]['msg']}") from exc
        except json.JSONDecodeError as exc:
            raise ProviderExecutionError("Groq no devolvió JSON válido.") from exc
        except Exception as exc:
            msg = str(exc)
            if "429" in msg or "rate_limit" in msg.lower():
                raise ProviderQuotaError(
                    "Cuota gratuita de Groq alcanzada (HTTP 429). Espera unos segundos o cambia a Gemini sin activar facturación."
                ) from exc
            raise ProviderExecutionError(f"Error al consultar Groq: {msg}") from exc