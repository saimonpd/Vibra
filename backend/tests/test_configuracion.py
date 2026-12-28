import os
import subprocess
import sys
from pathlib import Path

import pytest

from utils.configuracion import ErrorConfiguracion, comprobar_configuracion

BACKEND = Path(__file__).parent.parent
BUENA = '{"palabra": "alegre", "sentimiento": "positivo", "fecha": "2026-12-14T10:00:00"}\n'


def test_configuracion_correcta(tmp_path):
    fichero = tmp_path / "palabras.jsonl"
    fichero.write_text(BUENA + "\n", encoding="utf-8")
    comprobar_configuracion([fichero, tmp_path / "aun_no_existe.jsonl"])


@pytest.mark.parametrize("valor", ["", "   ", "tu_clave_aquí"])
def test_sin_clave_de_gemini_se_detiene(monkeypatch, valor):
    monkeypatch.setenv("GEMINI_API_KEY", valor)
    with pytest.raises(ErrorConfiguracion, match="GEMINI_API_KEY"):
        comprobar_configuracion([])


def test_password_de_ejemplo_se_detiene(monkeypatch):
    monkeypatch.setenv("ADMIN_PASSWORD", "cual_tu_quieras")
    with pytest.raises(ErrorConfiguracion, match="ADMIN_PASSWORD"):
        comprobar_configuracion([])


def test_sin_password_solo_avisa(monkeypatch, caplog):
    monkeypatch.setenv("ADMIN_PASSWORD", "")
    comprobar_configuracion([])
    assert "ADMIN_PASSWORD" in caplog.text


@pytest.mark.parametrize("mala", ["esto no es json", '{"palabra": "alegre"}', "[]"])
def test_datos_danados_indican_la_linea(tmp_path, mala):
    fichero = tmp_path / "palabras.jsonl"
    fichero.write_text(BUENA + mala + "\n", encoding="utf-8")
    with pytest.raises(ErrorConfiguracion, match="palabras.jsonl, línea 2"):
        comprobar_configuracion([fichero])


def test_el_programa_no_arranca_sin_la_clave(tmp_path):
    """Prueba de verdad: arranca main.py en otro proceso y comprueba que se detiene."""
    codigo = (
        "import pathlib, sys; from utils import registro_logs; "
        "registro_logs.CARPETA_LOGS = pathlib.Path(sys.argv[1]); import main"
    )
    entorno = {**os.environ, "GEMINI_API_KEY": "", "PYTHONIOENCODING": "utf-8"}
    proceso = subprocess.run([sys.executable, "-c", codigo, str(tmp_path)], cwd=BACKEND, env=entorno,
                             capture_output=True, text=True, encoding="utf-8")

    assert proceso.returncode == 1
    assert "Traceback" not in proceso.stderr  # se detiene de forma ordenada, no porque algo reviente
    log = (tmp_path / "vibra.log").read_text(encoding="utf-8")
    assert "CRITICAL" in log and "GEMINI_API_KEY" in log
