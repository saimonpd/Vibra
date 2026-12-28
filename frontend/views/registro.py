import streamlit as st

from utils.envio_palabras import enviar_palabra, guardar_sin_enviar, reenviar_guardadas
from utils.lista_emociones import emociones

st.header("Cuestionario de sentimientos")

# Si quedaron palabras de una caída anterior, intentamos enviarlas ahora
reenviar_guardadas()

with st.form("cuestionario_alumno"):
    seleccionador_emociones = st.pills(
        "¿Que palabra define tus sentimientos ahora mismo?",
        options=emociones.keys(),
        format_func=lambda option: emociones[option],
        selection_mode="single",
    )
    palabra = st.text_input(
        "Otra: (Si escribes aqui, lo seleccionado arriba no contara.)",
        max_chars=30,  # el mismo límite que tiene el backend
    )
    terminado = st.form_submit_button("Enviar")

if terminado:
    palabra_a_enviar = palabra.strip()
    if not palabra_a_enviar and seleccionador_emociones is not None:
        palabra_a_enviar = emociones[seleccionador_emociones]

    if not palabra_a_enviar:
        st.warning("Para enviar tienes que seleccionar una emocion o escribir algo.")
    else:
        resultado = enviar_palabra(palabra_a_enviar)
        if resultado == "ok":
            st.success("¡Gracias por tu respuesta!")
        elif resultado == "sin_servicio":
            guardar_sin_enviar(palabra_a_enviar)
            st.success("¡Gracias! Hemos guardado tu respuesta y se enviará en cuanto vuelva el servicio.")
        else:
            st.error("No hemos podido aceptar esa palabra. Prueba con otra.")