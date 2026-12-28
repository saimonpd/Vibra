"""Preparación común. Los tests no usan la red ni el fichero real de palabras sin enviar."""
import os
import tempfile
from pathlib import Path

os.environ["API_URL"] = "http://api-de-prueba"

from utils import registro_logs

registro_logs.CARPETA_LOGS = Path(tempfile.mkdtemp())

import pytest
import requests

from utils import envio_palabras


class ApiFalsa:
    """Sustituye al backend: apunta lo que recibe y responde lo que le digamos."""

    def __init__(self):
        self.codigo = 200
        self.caida = False
        self.datos = []
        self.recibido = []

    def responder(self, metodo, url, **opciones):
        if self.caida:
            raise requests.exceptions.ConnectionError("API caída")
        self.recibido.append(opciones.get("json") or opciones.get("params"))
        respuesta = requests.Response()
        respuesta.status_code = self.codigo
        respuesta.json = lambda: self.datos
        return respuesta


@pytest.fixture(autouse=True)
def api(monkeypatch):
    falsa = ApiFalsa()
    monkeypatch.setattr(requests, "get", lambda url, **o: falsa.responder("GET", url, **o))
    monkeypatch.setattr(requests, "post", lambda url, **o: falsa.responder("POST", url, **o))
    monkeypatch.setattr(requests, "request", falsa.responder)
    return falsa


@pytest.fixture(autouse=True)
def fichero(tmp_path, monkeypatch):
    ruta = tmp_path / "datos" / "sin_enviar.jsonl"
    monkeypatch.setattr(envio_palabras, "FICHERO", ruta)
    return ruta
