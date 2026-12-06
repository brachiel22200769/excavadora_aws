import re
import unicodedata
from typing import Optional
from app.voice.config import (
    CATALOGO_COMANDOS,
    VOICE_WAKE_WORD,
    MIN_SIMULATED_DURATION_MS,
    MAX_SIMULATED_DURATION_MS,
    DEFAULT_SIMULATED_DURATION_MS,
)
from app.voice.schemas import AIProposalRaw

NEGATION_PATTERNS = [
    r"\bno\s+(avances?|avanzar|retrocedas?|retroceder|gires?|girar|subas?|subir|bajes?|bajar|abras?|abrir|cierres?|cerrar|prendas?|enciendas?|apagues?|pites?|toques?|muevas?|mover|hagas?)\b",
    r"\bni\s+se\s+te\s+ocurra\b",
    r"\bjamas\b",
    r"\bnunca\b",
]

MULTI_INSTRUCTION_PATTERNS = [
    r"\b(y\s+luego|despues|y\s+despues|primero\b.*\bluego\b|entonces)\b",
]

ACTION_GROUPS = [
    r"\b(avanz\w*|adelante|frente)\b",
    r"\b(retroced\w*|atras|reversa)\b",
    r"\b(gira\w*|volte\w*)\s+(a\s+la\s+)?(izquierda|derecha)\b",
    r"\b(brazo|cabina)\s+(a\s+la\s+)?(izquierda|izq|derecha|der)\b",
    r"\b(garra|pala)\s+(arriba|abajo)\b|\b(sub\w*|baj\w*|levant\w*|abr\w*|cierr\w*|cerr\w*)\s+(la\s+)?(garra|pala)\b",
    r"\b(luz|luces|faros?)\b",
    r"\b(sonido|claxon|bocina|pita\w*)\b",
    r"\b(modo\s+demo|demo|demostracion)\b",
    r"\b(encendido|on/off|enciend\w*\s+la\s+excavadora|apag\w*\s+la\s+excavadora)\b",
    r"\b(deten\w*|para\w*|alto|stop|frena\w*)\b",
]


def normalizar_texto(texto: str) -> str:
    sin_acentos = "".join(
        c for c in unicodedata.normalize("NFD", texto or "")
        if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"\s+", " ", sin_acentos.lower()).strip()


def detectar_wake_word(transcripcion: str, wake_word: str = VOICE_WAKE_WORD) -> bool:
    norm = normalizar_texto(transcripcion)
    objetivo = normalizar_texto(wake_word)
    if not norm or not objetivo:
        return False
    return re.search(rf"\b{re.escape(objetivo)}\b", norm) is not None


def _contiene_negacion(norm: str) -> bool:
    return any(re.search(pat, norm) for pat in NEGATION_PATTERNS)


def _contiene_multiples_ordenes(norm: str) -> bool:
    if any(re.search(pat, norm) for pat in MULTI_INSTRUCTION_PATTERNS):
        return True
    coincidencias = sum(1 for pat in ACTION_GROUPS if re.search(pat, norm))
    return coincidencias >= 2


def validar_propuesta_segura(
    propuesta: AIProposalRaw,
    wake_word: str = VOICE_WAKE_WORD,
) -> tuple[bool, Optional[int], Optional[int], str, bool]:
    """
    Aplica barreras deterministas en Python sobre la propuesta de la IA.
    Devuelve: (valido, codigo, duracion_ms, motivo, wake_word_detectada).
    """
    transcripcion = (propuesta.transcripcion or "").strip()
    norm = normalizar_texto(transcripcion)

    if not norm or len(norm) < 2:
        return False, None, None, "Silencio o audio sin voz reconocible.", False

    wake_ok = detectar_wake_word(transcripcion, wake_word)
    if not wake_ok:
        return (
            False,
            None,
            None,
            f"Orden ignorada: falta la palabra clave '{wake_word}'.",
            False,
        )

    if _contiene_negacion(norm):
        return False, None, None, "Orden rechazada por contener una negación.", True

    if _contiene_multiples_ordenes(norm):
        return False, None, None, "Orden rechazada: solo se permite una instrucción por grabación.", True

    if not propuesta.valido or propuesta.codigo is None:
        motivo = propuesta.motivo.strip() or "La orden es ambigua o no corresponde al catálogo."
        return False, None, None, motivo, True

    if propuesta.codigo not in CATALOGO_COMANDOS:
        return False, None, None, "Código propuesto fuera del catálogo permitido.", True

    if propuesta.codigo in {5, 6, 7, 8, 13}:
        duracion = 0
    else:
        raw_dur = propuesta.duracion_ms if propuesta.duracion_ms is not None else DEFAULT_SIMULATED_DURATION_MS
        duracion = max(MIN_SIMULATED_DURATION_MS, min(MAX_SIMULATED_DURATION_MS, int(raw_dur)))

    motivo = propuesta.motivo.strip() or f"Propuesta lista para confirmar: {CATALOGO_COMANDOS[propuesta.codigo]}."
    return True, propuesta.codigo, duracion, motivo, True