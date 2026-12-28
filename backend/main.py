import logging
import sys
from pathlib import Path
from utils.configuracion import ErrorConfiguracion, comprobar_configuracion
from utils.registro_logs import configurar_logs

configurar_logs()
logger = logging.getLogger("vibra.api")

FICHERO_PALABRAS = Path(__file__).parent / "database" / "palabras.jsonl"
FICHERO_PENDIENTES = Path(__file__).parent / "database" / "pendientes.jsonl"

# Va ANTES del resto de imports: clasificador_ia crea el cliente de Gemini al importarse
# y sin la clave fallaría con un error mucho menos claro.
try:
    comprobar_configuracion([FICHERO_PALABRAS, FICHERO_PENDIENTES])
except ErrorConfiguracion as error:
    logger.critical(f"Vibra no puede arrancar:\n{error}")
    sys.exit(1)

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from datetime import datetime
from schemas.palabra_schema import Entrada, EntradaGuardada, PalabraRevision, ClasificacionManual, EntradaConFecha
from utils.autenticacion import comprobar_admin
from utils.revision import listar_revision, eliminar, clasificar_manual
import asyncio
from contextlib import asynccontextmanager
from database.repository.palabras_repository import RepositorioPalabras
from utils.analizador import clasificar
from utils.conteo_palabras import ConteoPalabra, conteo_palabras    
from schemas.palabra_schema import Entrada, EntradaGuardada
from utils.gestor_pendientes import procesar_pendientes

admin = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(comprobar_admin)])

repo = RepositorioPalabras(FICHERO_PALABRAS)
repo_pendientes = RepositorioPalabras(FICHERO_PENDIENTES)

INTERVALO_SEGUNDOS = 60

async def bucle_pendientes():
    """Cada INTERVALOS_SEGUNDOS (recomendado 60) se hace una revision de pendientes en pendientes.json y se analizan faltantes."""
    while True:
        try:
            resultado = await asyncio.to_thread(procesar_pendientes, repo, repo_pendientes)
            if resultado["analizadas"] > 0:
                logger.info(f"[timer] {resultado}")
        except Exception:
            logger.exception("[timer] Error procesando pendientes")

        await asyncio.sleep(INTERVALO_SEGUNDOS)

@asynccontextmanager
async def lifespan(app:FastAPI):
    tarea = asyncio.create_task(bucle_pendientes())
    logger.info("[timer] Procesamiento de pendientes activado")
    yield
    tarea.cancel()

app = FastAPI(
    title="Vibra API",
    description="Backend de la app de Vibra",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS es un mecanismo de seguridad de los navegadores que bloquea peticiones HTTP cuando el frontend intenta conectarse al
# backend que esta en una direccion o puerto diferentes 
app.add_middleware( # añade un middleware a mi web: capa intermedia que intercepta y procesa todas las peticiones
    CORSMiddleware, # componente encargado de inspeccionar cabeceras de peticiones HTTP y responder con los permisos adecuados
    allow_origins=["*"], # permite a cualquier dominio hacerme peticiones
    allow_methods=["*"], # define los metodos HTTP permitidos ( GET, POST, PUT...) que te pueden hacer
    allow_headers=["*"], # controla que cabeceras HTTP custom pueden enviarme (Authorization, Content-Type...)
)

@app.exception_handler(Exception)
def error_inesperado(request: Request, error: Exception):
    """Cualquier error no previsto queda en el log; el cliente solo recibe un mensaje genérico."""
    logger.error(f"Error inesperado en {request.method} {request.url.path}", exc_info=error)
    return JSONResponse(status_code=500, content={"detail": "Error interno del servidor"})

# ------RUTAS ABIERTAS------

@app.post("/palabras", response_model=EntradaGuardada)
def anadir_palabra(entrada: EntradaConFecha):
    """Recibe una palabra, calcula su sentimiento y la guarda."""
    ahora = datetime.now()
    # Si llega con fecha (reenvío del frontend) se respeta, pero nunca una futura
    fecha = min(entrada.fecha or ahora, ahora).isoformat(timespec="seconds")

    palabra = entrada.palabra
    palabra_analizada = clasificar(palabra)
    if palabra_analizada in ["positivo", "negativo", "neutro"]:
        return repo.guardar(palabra=palabra, sentimiento=palabra_analizada, fecha=fecha)
    return repo_pendientes.guardar(palabra=palabra, sentimiento="pendiente", fecha=fecha)

@app.get("/conteo", response_model=list[ConteoPalabra])
def conteo(dia: str | None = None):
    return conteo_palabras(repo, dia)
    
@app.get("/salud")
def salud():
    return {"estado": "ok", "total_registros": repo.contar_registros()}

# ------RUTAS CERRADAS------

@admin.post("/pendientes/procesar")
def procesar():
    """Procesa las palabras pendientes, devuelve: cuantos analizados y faltan por analizar (pendiente y no-emocion)"""
    return procesar_pendientes(repo, repo_pendientes)

@admin.get("/listapalabras", response_model=list[EntradaGuardada])
def obtener_palabras(dia: str | None = None):
    """Devuelve las palabras guardadas, opcionalmente de un día (AAAA-MM-DD)."""
    return repo.obtener_por_dia(dia)

@admin.get("/revision", response_model=list[PalabraRevision])
def obtener_revision():
    """Devuelve las palabras que esperan revisión humana."""
    return listar_revision(repo_pendientes)

@admin.post("/revision/clasificar")
def clasificar_revision(datos: ClasificacionManual):
    """Pasa una palabra en revisión al historial con el sentimiento elegido."""
    movidos = clasificar_manual(repo, repo_pendientes, datos.palabra, datos.sentimiento)
    if movidos == 0:
        raise HTTPException(status_code=404, detail="Esa palabra no está en revisión")
    return {"movidos": movidos}

@admin.post("/revision/eliminar")
def eliminar_revision(datos: Entrada):
    """Borra de la cola una palabra en revisión."""
    eliminados = eliminar(repo_pendientes, datos.palabra)
    if eliminados == 0:
        raise HTTPException(status_code=404, detail="Esa palabra no está en revisión")
    return {"eliminados": eliminados}

app.include_router(admin) 