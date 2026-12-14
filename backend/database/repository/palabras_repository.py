from pathlib import Path
import json
import threading

class RepositorioPalabras:
    def __init__(self, ruta_fichero: Path):
        self.fichero = ruta_fichero
        self._lock = threading.Lock()

    def guardar(self, palabra: str, sentimiento: str, fecha: str) -> dict:
        """Añade una nueva palabra y su informacion al fichero JSONL."""
        registro = {"palabra": palabra, "sentimiento": sentimiento, "fecha": fecha}
        with self._lock:  # espera si alguien está reescribiendo el fichero
            with open(self.fichero, "a", encoding="utf-8") as f:
                f.write(json.dumps(registro, ensure_ascii=False) + "\n")
        return registro

    def modificar(self, transformar) -> None:
        """Lee el fichero, aplica 'transformar' a la lista y lo reescribe entero.
        Todo dentro del candado: nadie puede añadir una línea a mitad del proceso."""
        with self._lock:
            registros = self.obtener_por_dia()
            nuevos = transformar(registros)
            with open(self.fichero, "w", encoding="utf-8") as f:  # "w" = sobrescribir
                for r in nuevos:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")

    def obtener_por_dia(self, dia: str | None = None) -> list:
        """Lee el fichero y filtra opcionalmente por día."""
        if not self.fichero.exists():
            return []
            
        resultado = []
        with open(self.fichero, "r", encoding="utf-8") as f:
            for linea in f:
                linea = linea.strip()
                if not linea:
                    continue
                registro = json.loads(linea)
                if dia is None or registro["fecha"].startswith(dia):
                    resultado.append(registro)
        return resultado

    def contar_registros(self) -> int:
        """Cuenta el total de registros en el fichero."""
        if not self.fichero.exists():
            return 0
        with open(self.fichero, "r", encoding="utf-8") as f:
            return sum(1 for linea in f if linea.strip())