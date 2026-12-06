import pytest
from pydantic import ValidationError
from app.voice.schemas import AIProposalRaw
from app.voice.validator import validar_propuesta_segura


def test_propuesta_valida_con_wake_word():
    raw = AIProposalRaw(
        valido=True,
        transcripcion="Dora avanza dos segundos",
        codigo=2,
        duracion_ms=2000,
        motivo="Comando de avance",
    )
    valido, codigo, duracion, motivo, wake_ok = validar_propuesta_segura(raw, wake_word="dora")
    assert valido is True
    assert codigo == 2
    assert duracion == 2000
    assert wake_ok is True


def test_rechaza_sin_wake_word():
    raw = AIProposalRaw(
        valido=True,
        transcripcion="Avanza por favor",
        codigo=2,
        duracion_ms=1500,
        motivo="Avance",
    )
    valido, codigo, duracion, motivo, wake_ok = validar_propuesta_segura(raw, wake_word="dora")
    assert valido is False
    assert codigo is None
    assert wake_ok is False


def test_rechaza_negacion_incluso_si_ia_dice_valido():
    raw = AIProposalRaw(
        valido=True,
        transcripcion="Dora no avances",
        codigo=1,
        duracion_ms=1500,
        motivo="Error simulado de IA",
    )
    valido, codigo, duracion, motivo, wake_ok = validar_propuesta_segura(raw, wake_word="dora")
    assert valido is False
    assert codigo is None


def test_rechaza_multiples_instrucciones():
    raw = AIProposalRaw(
        valido=True,
        transcripcion="Dora avanza y luego gira a la derecha",
        codigo=1,
        duracion_ms=1500,
        motivo="Múltiples órdenes",
    )
    valido, codigo, duracion, motivo, wake_ok = validar_propuesta_segura(raw, wake_word="dora")
    assert valido is False
    assert codigo is None


def test_rechaza_silencio():
    raw = AIProposalRaw(valido=False, transcripcion="   ", codigo=None, duracion_ms=None, motivo="")
    valido, codigo, duracion, motivo, wake_ok = validar_propuesta_segura(raw, wake_word="dora")
    assert valido is False
    assert codigo is None


def test_pydantic_rechaza_codigo_fuera_de_catalogo():
    with pytest.raises(ValidationError):
        AIProposalRaw(valido=True, transcripcion="Dora vuela", codigo=99, duracion_ms=1500, motivo="")


def test_pydantic_rechaza_campos_extra():
    with pytest.raises(ValidationError):
        AIProposalRaw(
            valido=True,
            transcripcion="Dora avanza",
            codigo=1,
            duracion_ms=1500,
            motivo="",
            ruta_inventada="/api/hack",
        )