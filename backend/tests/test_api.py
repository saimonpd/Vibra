from datetime import datetime

import pytest

import main

RUTAS_ADMIN = [
    ("GET", "/admin/listapalabras"),
    ("GET", "/admin/revision"),
    ("POST", "/admin/pendientes/procesar"),
    ("POST", "/admin/revision/clasificar"),
    ("POST", "/admin/revision/eliminar"),
]


def test_salud(api):
    assert api.get("/salud").json() == {"estado": "ok", "total_registros": 0}


def test_palabra_conocida_va_al_historial(api, repo, repo_pendientes):
    respuesta = api.post("/palabras", json={"palabra": "Alegre"})

    assert respuesta.status_code == 200
    assert respuesta.json()["sentimiento"] == "positivo"
    assert (repo.contar_registros(), repo_pendientes.contar_registros()) == (1, 0)


def test_palabra_desconocida_va_a_la_cola(api, repo, repo_pendientes):
    respuesta = api.post("/palabras", json={"palabra": "nervioso"})

    assert respuesta.json()["sentimiento"] == "pendiente"
    assert (repo.contar_registros(), repo_pendientes.contar_registros()) == (0, 1)


@pytest.mark.parametrize("datos", [
    {},
    {"palabra": ""},
    {"palabra": "x" * 31},
    {"palabra": "alegre", "fecha": "ayer"},
])
def test_datos_no_validos_se_rechazan(api, repo, repo_pendientes, datos):
    assert api.post("/palabras", json=datos).status_code == 422
    assert (repo.contar_registros(), repo_pendientes.contar_registros()) == (0, 0)


def test_reenvio_conserva_la_fecha_original(api):
    datos = {"palabra": "alegre", "fecha": "2026-12-01T10:00:00"}
    assert api.post("/palabras", json=datos).json()["fecha"] == "2026-12-01T10:00:00"


def test_fecha_futura_se_cambia_por_la_actual(api):
    datos = {"palabra": "alegre", "fecha": "2999-01-01T00:00:00"}
    fecha = api.post("/palabras", json=datos).json()["fecha"]
    assert datetime.fromisoformat(fecha) <= datetime.now()


def test_conteo_por_dia(api, repo):
    repo.guardar("alegre", "positivo", "2026-12-14T10:00:00")
    repo.guardar("alegre", "positivo", "2026-12-15T10:00:00")

    assert api.get("/conteo").json()[0]["cantidad"] == 2
    assert api.get("/conteo", params={"dia": "2026-12-14"}).json()[0]["cantidad"] == 1
    assert api.get("/conteo", params={"dia": "2020-01-01"}).json() == []


@pytest.mark.parametrize("metodo, ruta", RUTAS_ADMIN)
def test_admin_exige_la_password(api, metodo, ruta):
    assert api.request(metodo, ruta).status_code == 401
    assert api.request(metodo, ruta, headers={"X-Admin-Password": "otra"}).status_code == 401


def test_admin_cerrado_si_no_hay_password_configurada(api, admin, monkeypatch):
    monkeypatch.setattr("utils.autenticacion.ADMIN_PASSWORD", "")
    assert api.get("/admin/revision", headers=admin).status_code == 503


def test_clasificar_a_mano(api, admin, repo, repo_pendientes):
    repo_pendientes.guardar("teclado", "no_emocion", "2026-12-14T10:00:00")
    assert api.get("/admin/revision", headers=admin).json() == [{"palabra": "teclado", "cantidad": 1}]

    datos = {"palabra": "teclado", "sentimiento": "neutro"}
    respuesta = api.post("/admin/revision/clasificar", headers=admin, json=datos)

    assert respuesta.json() == {"movidos": 1}
    assert repo_pendientes.obtener_por_dia() == []
    assert repo.obtener_por_dia() == [{**datos, "fecha": "2026-12-14T10:00:00"}]


def test_eliminar_solo_borra_lo_que_esta_en_revision(api, admin, repo_pendientes):
    repo_pendientes.guardar("teclado", "no_emocion", "2026-12-14T10:00:00")
    repo_pendientes.guardar("teclado", "pendiente", "2026-12-14T11:00:00")
    datos = {"palabra": "teclado"}

    assert api.post("/admin/revision/eliminar", headers=admin, json=datos).json() == {"eliminados": 1}
    assert repo_pendientes.obtener_por_dia()[0]["sentimiento"] == "pendiente"
    assert api.post("/admin/revision/eliminar", headers=admin, json=datos).status_code == 404


def test_error_inesperado_queda_en_el_log_y_no_se_muestra(api, monkeypatch, caplog):
    def romper(*args):
        raise RuntimeError("detalle interno")
    monkeypatch.setattr(main, "conteo_palabras", romper)

    respuesta = api.get("/conteo")

    assert respuesta.status_code == 500
    assert "detalle interno" not in respuesta.text
    assert "GET /conteo" in caplog.text and "detalle interno" in caplog.text
