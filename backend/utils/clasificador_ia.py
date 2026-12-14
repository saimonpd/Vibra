from google import genai
from dotenv import load_dotenv
from utils.normalizador import normalizar
import os

load_dotenv()

API_KEY = os.environ.get("GEMINI_API_KEY")
client = genai.Client(api_key=API_KEY)

def clasificador_IA(palabra:str) -> str:
    respuesta_IA = _llamada_IA(palabra)
    respuesta_final = normalizar(respuesta_IA)
    return respuesta_final

def _llamada_IA(palabra:str):
    """Recibe una palabra tipo string, llama a la IA para que analice la palabra y devuelve su sentimiento."""
    interaction = client.interactions.create(
        model="gemini-3.1-flash-lite",
        input=f"""Clasifica esta palabra: {palabra} según la emoción que expresa un alumno al describir cómo se siente.
                    Responde SOLO con una de estas opciones:
                    - positivo
                    - neutro      (emoción neutra, como "indiferente" o "normal")
                    - negativo
                    - no_emocion  (la palabra no describe un estado de ánimo)"""
    )
    resultado = interaction.output_text
    return resultado  


