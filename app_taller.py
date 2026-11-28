import streamlit as st
import urllib.parse
from PIL import Image

# Configuración de la página
st.set_page_config(
    page_title="OSB Cars - Taller Automotriz",
    page_icon="🚗",
    layout="wide"
)

st.title("🚗 OSB Cars - Gestión y Diagnóstico Automotriz")
st.write("Asistente inteligente y control para talleres de reparación.")

# ==========================================
# SECCIÓN PRINCIPAL: TALLER Y MAYORDOMO
# ==========================================
st.sidebar.header("⚙️ Datos del Registro")

cliente_nombre = st.sidebar.text_input("Nombre del Cliente", placeholder="Ej. Juan Pérez")
vehiculo = st.sidebar.text_input("Vehículo (Marca / Modelo)", placeholder="Ej. Toyota Hilux")
placa = st.sidebar.text_input("Placa", placeholder="Ej. ABC-123")

# Función simulada del Mayordomo (ajusta o mantén tu función existente)
def consultar_mayordomo(prompt, imagen=None):
    # Aquí va la lógica de tu API o modelo conectado
    return f"Diagnóstico sugerido para el caso:\n- Verificar los puntos críticos mencionados.\n- Realizar escaneo OBD2 complementario.\n- Estado general evaluado correctamente."

# Datos del formulario
kilometraje = st.text_input("Kilometraje", placeholder="Ej. 97,000 km")
estado_vehiculo = st.selectbox("Estado actual del vehículo", ["En revisión", "Esperando aprobación de presupuesto", "En reparación", "Listo para entrega"])
tipo_tarea = st.selectbox("¿Qué necesitas?", ["Mensaje de WhatsApp para el cliente", "Diagnóstico de falla + Mantenimiento preventivo por km", "Orden de servicio / Mantenimiento", "Consulta general"])
telefono_cliente = st.text_input("Número de WhatsApp del cliente (Ej. +51999999999 o 999999999)", placeholder="Opcional: para habilitar el botón directo")
detalle = st.text_area("Síntomas, códigos OBD2 o trabajos a realizar", placeholder="Ej. P0300, pérdida de potencia al acelerar, testigo check engine encendido...", height=110)

imagen_subida = st.file_uploader("📸 Subir foto de escáner OBD2, testigo del tablero o fuga (opcional)", type=["jpg", "jpeg", "png"])
if imagen_subida is not None:
    st.image(imagen_subida, caption="Imagen adjunta para análisis", width=300)

if st.button("Consultar al Mayordomo", type="primary", use_container_width=True):
    if not detalle.strip() and imagen_subida is None:
        st.warning("Escribe los síntomas, detalles o sube una foto antes de consultar.")
    else:
        prompt_completo = (
            f"Tarea solicitada: {tipo_tarea} \n"
            f"Estado del vehículo en taller: {estado_vehiculo} \n"
            f"Cliente: {cliente_nombre or 'Estimado cliente'} \n"
            f"Vehículo: {vehiculo or 'No especificado'} | Placa: {placa or 'N/A'} | Kilometraje: {kilometraje or 'No especificado'} \n"
            f"Detalle / Síntomas: {detalle or 'Revisar imagen adjunta'} \n"
            f"Nota: Si se indica kilometraje, menciona brevemente qué mantenimiento preventivo suele corresponder a ese recorrido."
        )
        img_pil = Image.open(imagen_subida) if imagen_subida is not None else None
        with st.spinner("Analizando caso en el taller..."):
            respuesta = consultar_mayordomo(prompt_completo, imagen=img_pil)
            st.session_state["ultima_respuesta"] = respuesta

if "ultima_respuesta" in st.session_state:
    st.subheader("📋 Respuesta del Asistente")
    respuesta_actual = st.text_area(
        "Puedes editar la respuesta antes de enviarla o incluirla en el PDF:",
        value=st.session_state["ultima_respuesta"],
        height=200
    )
    st.session_state["ultima_respuesta"] = respuesta_actual

    if telefono_cliente.strip():
        num_limpio = "".join(filter(str.isdigit, telefono_cliente))
        if len(num_limpio) == 9:
            num_limpio = "51" + num_limpio
        texto_codificado = urllib.parse.quote(respuesta_actual)
        url_whatsapp = f"https://wa.me/{num_limpio}?text={texto_codificado}"
        st.markdown(f"""
            <a href="{url_whatsapp}" target="_blank">
                <button style="background-color:#25D366; color:white; padding:12px 20px; border:none; border-radius:5px; font-size:16px; font-weight:bold; cursor:pointer; width:100%; margin-top:10px;">
                    💬 Abrir WhatsApp con el mensaje listo
                </button>
            </a>
        """, unsafe_allow_html=True)

    st.divider()
    st.caption("También puedes copiar el texto directamente:")
    st.code(respuesta_actual, language=None)

# ==========================================
# SECCIÓN DE SUSCRIPCIÓN Y PAGOS (S/ 500 / MES)
# ==========================================
st.divider()
st.subheader("💳 Suscripción OSB Cars - S/ 500.00 / mes")
st.write("Mantén tu taller conectado con herramientas de diagnóstico y gestión ilimitadas. Escanea el código QR para realizar tu pago mensual:")

col_qr, col_comprobante = st.columns(2)

with col_qr:
    st.image("mi_qr_image.png", width=260, caption="Yape / Plin - OSB Cars")
    st.info("💡 **Monto mensual:** S/ 500.00\n\nUna vez realizado el pago, adjunta tu captura al lado.")

with col_comprobante:
    st.markdown("### Adjuntar Comprobante")
    archivo_pago = st.file_uploader(
        "Sube la captura de tu transferencia o voucher", 
        type=["png", "jpg", "jpeg"]
    )
    
    if archivo_pago is not None:
        st.image(archivo_pago, caption="Vista previa del comprobante", width=220)
        if st.button("✅ Enviar comprobante de pago", type="primary"):
            st.success("¡Comprobante recibido con éxito! En breve validaremos tu depósito para activar tu acceso mensual por S/ 500.")
