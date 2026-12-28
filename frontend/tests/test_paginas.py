"""Ejecuta las páginas de verdad, sin navegador, con la API simulada."""
from datetime import date
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from utils.configuracion import problema_configuracion
from utils.grafico_nube import generar_nube

FRONTEND = Path(__file__).parent.parent
FILA = {"palabra": "alegre", "sentimiento": "positivo", "cantidad": 6, "fecha": "2026-12-14T10:00:00"}


def abrir(pagina: str) -> AppTest:
    return AppTest.from_file(str(FRONTEND / pagina), default_timeout=30).run()


def enviar(app: AppTest, palabra: str) -> None:
    app.text_input[0].set_value(palabra)
    app.button[0].click().run()


@pytest.mark.parametrize("valor", ["", "127.0.0.1:8000"])
def test_sin_api_url_la_app_se_detiene(monkeypatch, valor, caplog):
    monkeypatch.setenv("API_URL", valor)
    app = abrir("app.py")

    assert "no está disponible" in app.error[0].value
    assert len(app.title) == 0  # no se ha cargado ninguna página
    assert "API_URL" in caplog.text


def test_con_api_url_la_app_carga():
    assert problema_configuracion() is None
    app = abrir("app.py")
    assert not app.exception and not app.error
    assert "Hola" in app.title[0].value


def test_error_inesperado_en_una_pagina_queda_en_el_log(monkeypatch, caplog):
    def romper(*args, **kwargs):
        raise RuntimeError("detalle interno")
    monkeypatch.setattr("streamlit.divider", romper)  # la usa la página de inicio

    app = abrir("app.py")

    assert "error inesperado" in app.error[0].value
    assert not app.exception
    assert "detalle interno" in caplog.text


def test_cuestionario_envia_la_palabra(api):
    app = abrir("views/registro.py")
    enviar(app, "  nervioso ")
    assert api.recibido == [{"palabra": "nervioso"}]
    assert app.success


def test_cuestionario_vacio_no_envia(api):
    app = abrir("views/registro.py")
    app.button[0].click().run()
    assert app.warning and api.recibido == []


def test_cuestionario_con_la_api_caida_guarda_la_palabra(api, fichero):
    api.caida = True
    app = abrir("views/registro.py")
    enviar(app, "alegre")
    assert "guardado" in app.success[0].value
    assert "alegre" in fichero.read_text(encoding="utf-8")


def test_nube_pide_el_dia_elegido(api):
    api.datos = [FILA]
    app = abrir("views/nube.py")
    app.radio[0].set_value("Hoy").run()
    app.radio[0].set_value("Otro día").run()
    app.date_input[0].set_value(date(2026, 12, 14)).run()

    hoy = date.today().isoformat()
    assert [p["dia"] for p in api.recibido] == [None, hoy, hoy, "2026-12-14"]
    assert not app.exception


def test_nube_con_la_api_caida(api):
    api.caida = True
    assert "no está disponible" in abrir("views/nube.py").error[0].value


def test_grafico_admite_una_palabra_con_dos_sentimientos():
    assert generar_nube([FILA, {**FILA, "sentimiento": "neutro", "cantidad": 1}])


@pytest.mark.parametrize("codigo, entra", [(200, True), (401, False), (503, False)])
def test_acceso_admin(api, codigo, entra):
    api.codigo = codigo
    app = abrir("views/admin.py")
    enviar(app, "una-password")
    assert ("admin_password" in app.session_state) is entra
