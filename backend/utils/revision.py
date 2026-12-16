from collections import Counter

from database.repository.palabras_repository import RepositorioPalabras
from schemas.palabra_schema import PalabraRevision


def _en_revision(registro: dict) -> bool:
    """True si el registro está esperando a una persona."""
    return registro["sentimiento"] == "no_emocion"


def listar_revision(repo_pendientes: RepositorioPalabras) -> list[PalabraRevision]:
    """Devuelve las palabras 'no_emocion' agrupadas, sin tocar el fichero."""
    registros = [r for r in repo_pendientes.obtener_por_dia() if _en_revision(r)]
    contador = Counter(r["palabra"] for r in registros)

    return [
        PalabraRevision(
            palabra=palabra,
            cantidad=cantidad,
        )
        for palabra, cantidad in contador.most_common()
    ]


def eliminar(repo_pendientes: RepositorioPalabras, palabra: str) -> int:
    """Borra de la cola todos los 'no_emocion' de esa palabra. Devuelve cuántos ha borrado."""
    eliminados = 0

    def quitar(actuales: list[dict]) -> list[dict]:
        nonlocal eliminados
        nuevos = []
        for r in actuales:
            if r["palabra"] == palabra and _en_revision(r):
                eliminados += 1
            else:
                nuevos.append(r)
        return nuevos

    repo_pendientes.modificar(quitar)
    return eliminados

def clasificar_manual(repo: RepositorioPalabras, repo_pendientes: RepositorioPalabras, palabra: str,  sentimiento_nuevo: str) -> int:
    """Clasificamos una palabra manualmente desde el frontend y la movemos de pendientes.jsonl hacia palabras.jsonl"""
    guardados: set[tuple[str, str]] = set()  # (palabra, fecha) ya copiados al historial
    movidos = 0

    # 1 - Copiar al historial, con la fecha ORIGINAL
    for r in repo_pendientes.obtener_por_dia():
        if r["palabra"] == palabra and _en_revision(r):
            repo.guardar(palabra=r["palabra"], sentimiento=sentimiento_nuevo, fecha=r["fecha"])
            guardados.add((r["palabra"], r["fecha"]))
            movidos += 1

    # 2 - Quitar de la cola SOLO lo que hemos copiado
    def quitar(actuales: list[dict]) -> list[dict]:
        nuevos = []
        for r in actuales:
            ya_copiado = (r["palabra"], r["fecha"]) in guardados
            if not (_en_revision(r) and ya_copiado):
                nuevos.append(r)
        return nuevos

    if guardados:
        repo_pendientes.modificar(quitar)
    return movidos