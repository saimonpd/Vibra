"""Preparación común. Los tests nunca tocan los datos reales ni llaman a Gemini."""
import os
import tempfile
from pathlib import Path

# Antes de importar main: load_dotenv() no pisa las variables que ya existen
os.environ["GEMINI_API_KEY"] = "clave-de-prueba"
os.environ["ADMIN_PASSWORD"] = "password-de-prueba"

from utils import registro_logs

registro_logs.CARPETA_LOGS = Path(tempfile.mkdtemp())

import pytest
from fastapi.testclient import TestClient

import main
from database.repository.palabras_repository import RepositorioPalabras
from utils import autenticacion, clasificador_ia


@pytest.fixture(autouse=True)
def sin_gemini(monkeypatch):
    """Si un test olvida simular la IA, falla en lugar de gastar cuota."""
    def prohibido(palabra):
        raise RuntimeError("IA no simulada en este test")
    monkeypatch.setattr(clasificador_ia, "_llamada_IA", prohibido)


@pytest.fixture
def repo(tmp_path):
    return RepositorioPalabras(tmp_path / "palabras.jsonl")


@pytest.fixture
def repo_pendientes(tmp_path):
    return RepositorioPalabras(tmp_path / "pendientes.jsonl")


@pytest.fixture
def api(repo, repo_pendientes, monkeypatch):
    """Cliente de la API con ficheros temporales. Sin 'with', el temporizador no arranca."""
    monkeypatch.setattr(main, "repo", repo)
    monkeypatch.setattr(main, "repo_pendientes", repo_pendientes)
    monkeypatch.setattr(autenticacion, "ADMIN_PASSWORD", "password-de-prueba")
    return TestClient(main.app, raise_server_exceptions=False)


@pytest.fixture
def admin():
    return {"X-Admin-Password": "password-de-prueba"}
