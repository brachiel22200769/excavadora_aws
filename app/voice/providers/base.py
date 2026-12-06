from abc import ABC, abstractmethod
from app.voice.schemas import AIProposalRaw


class ProviderQuotaError(Exception):
    """Lanzada cuando el proveedor gratuito devuelve HTTP 429 / cuota excedida."""


class ProviderConfigError(Exception):
    """Lanzada cuando falta la API key del proveedor en .env."""


class ProviderExecutionError(Exception):
    """Lanzada ante fallos de red, timeout o formato inválido del proveedor."""


class VoiceAIProvider(ABC):
    name: str
    model_label: str

    @abstractmethod
    def interpret_audio(self, audio_bytes: bytes, mime_type: str, filename: str) -> AIProposalRaw:
        """Recibe audio en memoria y retorna una propuesta validada por AIProposalRaw."""