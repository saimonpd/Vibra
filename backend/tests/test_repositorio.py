from concurrent.futures import ThreadPoolExecutor

from utils.conteo_palabras import conteo_palabras


def test_fichero_inexistente_esta_vacio(repo):
    assert repo.obtener_por_dia() == []
    assert repo.contar_registros() == 0


def test_guardar_y_filtrar_por_dia(repo):
    repo.guardar("ilusión", "positivo", "2026-12-14T10:00:00")
    repo.guardar("triste", "negativo", "2026-12-15T10:00:00")

    assert repo.contar_registros() == 2
    assert repo.obtener_por_dia("2026-12-14") == [
        {"palabra": "ilusión", "sentimiento": "positivo", "fecha": "2026-12-14T10:00:00"}
    ]


def test_envios_simultaneos_no_se_pierden(repo):
    with ThreadPoolExecutor(max_workers=10) as hilos:
        for _ in range(100):
            hilos.submit(repo.guardar, "alegre", "positivo", "2026-12-14T10:00:00")

    assert len(repo.obtener_por_dia()) == 100


def test_conteo_agrupa_ordena_y_filtra(repo):
    repo.guardar("triste", "negativo", "2026-12-14T09:00:00")
    repo.guardar("alegre", "positivo", "2026-12-14T10:00:00")
    repo.guardar("alegre", "positivo", "2026-12-15T10:00:00")

    primera = conteo_palabras(repo)[0]
    assert (primera.palabra, primera.cantidad, primera.fecha) == ("alegre", 2, "2026-12-15T10:00:00")
    assert [f.cantidad for f in conteo_palabras(repo, "2026-12-14")] == [1, 1]
