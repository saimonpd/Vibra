from utils import gestor_pendientes
from utils.gestor_pendientes import procesar_pendientes

FECHA = "2026-12-14T10:00:00"


def simular_ia(monkeypatch, respuestas: dict) -> list:
    """Sustituye a Gemini. Devuelve la lista de palabras por las que se ha preguntado."""
    preguntadas = []

    def falsa(palabra):
        preguntadas.append(palabra)
        respuesta = respuestas[palabra]
        if isinstance(respuesta, Exception):
            raise respuesta
        return respuesta

    monkeypatch.setattr(gestor_pendientes, "clasificador_IA", falsa)
    return preguntadas


def test_mueve_al_historial_con_su_fecha_y_pregunta_una_vez(repo, repo_pendientes, monkeypatch):
    preguntadas = simular_ia(monkeypatch, {"nervioso": "negativo"})
    repo_pendientes.guardar("nervioso", "pendiente", FECHA)
    repo_pendientes.guardar("nervioso", "pendiente", "2026-12-14T11:00:00")

    resultado = procesar_pendientes(repo, repo_pendientes)

    assert resultado == {"analizadas": 1, "movidas": 2, "revision_manual": 0}
    assert preguntadas == ["nervioso"]
    assert repo_pendientes.obtener_por_dia() == []
    assert repo.obtener_por_dia()[0] == {"palabra": "nervioso", "sentimiento": "negativo", "fecha": FECHA}


def test_no_emocion_espera_a_una_persona(repo, repo_pendientes, monkeypatch):
    preguntadas = simular_ia(monkeypatch, {"teclado": "no_emocion"})
    repo_pendientes.guardar("teclado", "pendiente", FECHA)

    procesar_pendientes(repo, repo_pendientes)
    procesar_pendientes(repo, repo_pendientes)  # la segunda ronda ya no debe preguntar

    assert preguntadas == ["teclado"]
    assert repo_pendientes.obtener_por_dia()[0]["sentimiento"] == "no_emocion"
    assert repo.obtener_por_dia() == []


def test_si_la_ia_falla_no_se_pierde_nada_y_queda_en_el_log(repo, repo_pendientes, monkeypatch, caplog):
    simular_ia(monkeypatch, {"nervioso": ConnectionError("sin red")})
    repo_pendientes.guardar("nervioso", "pendiente", FECHA)

    procesar_pendientes(repo, repo_pendientes)

    assert repo_pendientes.obtener_por_dia()[0]["sentimiento"] == "pendiente"
    assert "sin red" in caplog.text
    assert "nervioso" not in caplog.text  # anonimato: la palabra no va al log


def test_respuesta_no_valida_sigue_pendiente_y_avisa(repo, repo_pendientes, monkeypatch, caplog):
    simular_ia(monkeypatch, {"nervioso": "positivo."})
    repo_pendientes.guardar("nervioso", "pendiente", FECHA)

    procesar_pendientes(repo, repo_pendientes)

    assert repo_pendientes.obtener_por_dia()[0]["sentimiento"] == "pendiente"
    assert "no válida" in caplog.text


def test_maximo_quince_palabras_por_ronda(repo, repo_pendientes, monkeypatch):
    palabras = [f"palabra{i}" for i in range(20)]
    preguntadas = simular_ia(monkeypatch, dict.fromkeys(palabras, "neutro"))
    for palabra in palabras:
        repo_pendientes.guardar(palabra, "pendiente", FECHA)

    procesar_pendientes(repo, repo_pendientes)

    assert len(preguntadas) == 15
    assert repo_pendientes.contar_registros() == 5
