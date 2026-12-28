import json

import pytest

from utils.envio_palabras import enviar_palabra, guardar_sin_enviar, reenviar_guardadas


@pytest.mark.parametrize("codigo, esperado", [
    (200, "ok"), (422, "rechazada"), (500, "sin_servicio"), (404, "sin_servicio"),
])
def test_resultado_segun_la_respuesta(api, codigo, esperado):
    api.codigo = codigo
    assert enviar_palabra("alegre") == esperado


def test_api_caida_queda_en_el_log_sin_la_palabra(api, caplog):
    api.caida = True
    assert enviar_palabra("nervioso") == "sin_servicio"
    assert "API caída" in caplog.text
    assert "nervioso" not in caplog.text


def test_reenvia_con_su_fecha_y_borra_el_fichero(api, fichero):
    guardar_sin_enviar("ilusión")
    guardado = json.loads(fichero.read_text(encoding="utf-8"))

    reenviar_guardadas()

    assert api.recibido == [guardado]
    assert not fichero.exists()


def test_si_sigue_caida_no_se_pierde_nada(api, fichero):
    guardar_sin_enviar("alegre")
    guardar_sin_enviar("triste")
    antes = fichero.read_text(encoding="utf-8")
    api.caida = True

    reenviar_guardadas()

    assert fichero.read_text(encoding="utf-8") == antes


def test_una_rechazada_no_bloquea_la_cola(api, fichero):
    api.codigo = 422
    guardar_sin_enviar("alegre")
    guardar_sin_enviar("triste")

    reenviar_guardadas()

    assert len(api.recibido) == 2
    assert not fichero.exists()
