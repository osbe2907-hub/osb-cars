import os
import sqlite3
import urllib.parse
from datetime import datetime, timedelta
import pandas as pd
import streamlit as st
from fpdf import FPDF
from PIL import Image
from google import genai
from google.genai import types
from supabase import create_client, Client

# --- CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(page_title="Asistente Taller OSB CARS", page_icon="🔧", layout="wide")

# --- CONFIGURACIÓN DE SUPABASE (LICENCIAS Y USUARIOS) ---
SUPABASE_URL = "https://vgycglaephvxzpjshgwd.supabase.co"
SUPABASE_KEY = "sb_publishable_cpMyJTGbkxOwsjdRJYUcFA_STK9dZ6v"
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# --- CONFIGURACIÓN DE PAGOS (PREXPE / DALE / TRANSFERENCIA) ---
ADMIN_WHATSAPP = "51981611813"  # Tu número actualizado
PRECIO_SUSCRIPCION = 500.0     # Monto mensual en Soles (S/)

# --- SISTEMA DE LOGIN Y CONTROL DE SUSCRIPCIÓN ---
if "autenticado" not in st.session_state:
    st.session_state.autenticado = False
    st.session_state.usuario_actual = ""
    st.session_state.nombre_taller = ""

if not st.session_state.autenticado:
    st.title("🔐 Acceso Comercial - OSB Cars SaaS")
    st.caption("Plataforma exclusiva para talleres mecánicos afiliados.")
    
    tab_login, tab_registro, tab_pago = st.tabs(["Iniciar Sesión", "Registrar Nuevo Taller (¡5 Días Gratis!)", "💳 Pagar / Renovar Membresía"])

    with tab_login:
        user_input = st.text_input("Usuario del Taller")
        pass_input = st.text_input("Contraseña", type="password")
        if st.button("Iniciar Sesión", type="primary"):
            if user_input.strip().lower() == "taller_central" and pass_input == "osbcars2026":
                st.session_state.autenticado = True
                st.session_state.usuario_actual = "taller_central"
                st.session_state.nombre_taller = "OSB Cars Central"
                st.rerun()
            else:
                try:
                    res = supabase.table("usuarios_talleres").select("*").eq("usuario", user_input.strip().lower()).eq("password", pass_input).execute()
                    if res.data:
                        cuenta = res.data[0]
                        if cuenta.get("activo", False):
                            fecha_exp_str = cuenta.get("fecha_expiracion")
                            hoy = datetime.now().date()
                            expirado = False
                            if fecha_exp_str:
                                fecha_exp = datetime.strptime(fecha_exp_str.split("T")[0], "%Y-%m-%d").date()
                                if hoy > fecha_exp:
                                    expirado = True
                            if expirado:
                                st.warning(f"⚠️ Tu periodo de prueba o suscripción venció el {fecha_exp.strftime('%d/%m/%Y')}. Ve a la pestaña 'Pagar / Renovar' para actualizar tu membresía.")
                            else:
                                st.session_state.autenticado = True
                                st.session_state.usuario_actual = cuenta["usuario"]
                                st.session_state.nombre_taller = cuenta.get("nombre_taller", "Taller")
                                st.rerun()
                        else:
                            st.warning("⏳ Tu cuenta está inactiva. Realiza el pago en la pestaña 'Pagar / Renovar'.")
                    else:
                        st.error("❌ Usuario o contraseña incorrectos.")
                except Exception as e:
                    st.error(f"Error de conexión: {e}")

    with tab_registro:
        st.subheader("🚀 Solicita tu cuenta con 5 Días de Prueba Gratis")
        nuevo_taller = st.text_input("Nombre de tu Taller")
        nuevo_tel = st.text_input("WhatsApp de contacto")
        nuevo_user = st.text_input("Crea un Usuario (sin espacios)")
        nueva_pass = st.text_input("Crea una Contraseña", type="password")
        
        if st.button("Registrarme y Obtener Prueba Gratis", type="primary"):
            if nuevo_taller and nuevo_user and nueva_pass:
                try:
                    fecha_prueba = (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d")
                    supabase.table("usuarios_talleres").insert({
                        "usuario": nuevo_user.strip().lower(),
                        "password": nueva_pass,
                        "nombre_taller": nuevo_taller,
                        "telefono": nuevo_tel,
                        "activo": True,
                        "fecha_expiracion": fecha_prueba
                    }).execute()
                    st.success("✅ ¡Registro exitoso! Ya tienes 5 días de acceso libre. Puedes iniciar sesión en la primera pestaña.")
                except Exception:
                    st.error("⚠️ Ese nombre de usuario ya existe. Intenta con otro.")
            else:
                st.warning("Por favor completa todos los campos obligatorios.")

    with tab_pago:
        st.subheader(f"💳 Suscripción OSB Cars - S/ {PRECIO_SUSCRIPCION:.2f} / mes")
        st.markdown("""
            Mantén tu taller conectado con herramientas de diagnóstico y gestión ilimitadas. Escanea tus códigos QR para realizar tu pago mensual:
        """)
        
        col_qr1, col_qr2 = st.columns(2)
        
        with col_qr1:
            try:
                st.image("mi_qr_Prexpe.png", caption="Prexpe - OSB Cars", width=220)
            except Exception:
                st.info("📲 No se encontró 'mi_qr_Prexpe.png' en GitHub")
                
        with col_qr2:
            try:
                st.image("mi_qr_Dale.png", caption="Dale - OSB Cars", width=220)
            except Exception:
                st.info("📲 No se encontró 'mi_qr_Dale.png' en GitHub")

        st.divider()
        st.subheader("Adjuntar Comprobante")
        taller_pago = st.text_input("Nombre de tu Taller o Usuario registrado")
        
        texto_mensaje = f"Hola, acabo de realizar el pago de mi suscripcion mensual (S/ {PRECIO_SUSCRIPCION}) para el taller '{taller_pago}'. Adjunto mi comprobante."
        msg_voucher = urllib.parse.quote(texto_mensaje)
        url_ws_pago = "https://wa.me/" + ADMIN_WHATSAPP + "?text=" + msg_voucher
        
        st.markdown(
            '<a href="' + url_ws_pago + '" target="_blank">'
            '<button style="background-color:#25D366; color:white; padding:12px 20px; border:none; border-radius:5px; font-size:16px; font-weight:bold; cursor:pointer; width:100%;">'
            '💬 Enviar Comprobante y Voucher por WhatsApp'
            '</button></a>',
            unsafe_allow_html=True
        )
        st.caption("Una vez verificado tu pago, tu cuenta será extendida por 30 días más de inmediato.")

    st.stop()

# --- CLIENTE GEMINI ---
client = genai.Client()

system_instruction = (
    "Eres el asesor técnico y de servicio al cliente del taller automotriz OSB Cars. "
    "Tu tono es profesional, servicial, preciso y directo. Ayudas a organizar órdenes de trabajo, "
    "dar posibles causas de fallas mecánicas según los síntomas descritos o imágenes de escáner/tablero, "
    "y redactar mensajes para los clientes. "
    "IMPORTANTE: Siempre saluda y firma todos los mensajes, órdenes y diagnósticos en nombre de 'OSB Cars' "
    "(por ejemplo: 'Atentamente, el equipo de OSB Cars'). Nunca uses la palabra 'Mayordomo'."
)

MODELOS = ['gemini-flash-lite-latest', 'gemini-flash-latest', 'gemini-3.8-flash']

def consultar_mayordomo(prompt, imagen=None):
    contenido = [prompt]
    if imagen is not None:
        contenido.append(imagen)
    for modelo in MODELOS:
        try:
            response = client.models.generate_content(
                model=modelo,
                contents=contenido,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    temperature=0.3,
                )
            )
            return response.text
        except Exception as e:
            err = str(e)
            if "503" in err or "UNAVAILABLE" in err or "429" in err or "RESOURCE_EXHAUSTED" in err:
                continue
            return f"Error al conectar con el mayordomo: {e}"
    return "Se alcanzó el límite temporal en todos los modelos gratuitos. Intenta más tarde o revisa tu cuota en Google AI Studio."

# --- BASE DE DATOS SQLITE (HISTORIAL POR PLACA) ---
def init_db():
    conn = sqlite3.connect("taller.db")
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS servicios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT,
            placa TEXT,
            vehiculo TEXT,
            kilometraje TEXT,
            cliente_nombre TEXT,
            whatsapp TEXT,
            estado TEXT,
            sintomas TEXT,
            diagnostico TEXT,
            total REAL
        )
    ''')
    conn.commit()
    conn.close()

def buscar_por_placa(placa):
    conn = sqlite3.connect("taller.db")
    df = pd.read_sql_query(
        "SELECT * FROM servicios WHERE placa = ? ORDER BY id DESC",
        conn,
        params=(placa.strip().upper(),)
    )
    conn.close()
    return df

def guardar_servicio(datos):
    conn = sqlite3.connect("taller.db")
    c = conn.cursor()
    c.execute('''
        INSERT INTO servicios (fecha, placa, vehiculo, kilometraje, cliente_nombre, whatsapp, estado, sintomas, diagnostico, total)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', datos)
    conn.commit()
    conn.close()

init_db()

# --- GENERADOR DE PDF (ORDEN / COTIZACIÓN) ---
def generar_pdf(placa, vehiculo, km, cliente, items_df, diagnostico):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 15)
    pdf.cell(0, 10, f"ORDEN DE SERVICIO Y COTIZACION - {st.session_state.nombre_taller}", ln=True, align="C")
    pdf.ln(4)

    pdf.set_font("Arial", "", 11)
    pdf.cell(0, 7, f"Fecha: {datetime.now().strftime('%d/%m/%Y %H:%M')} | Placa: {placa.upper() or 'N/A'}", ln=True)
    pdf.cell(0, 7, f"Vehiculo: {vehiculo or 'No especificado'} | Kilometraje: {km or 'N/A'}", ln=True)
    pdf.cell(0, 7, f"Cliente: {cliente or 'No especificado'}", ln=True)
    pdf.ln(5)

    pdf.set_font("Arial", "B", 10)
    pdf.cell(100, 8, "Descripcion", 1)
    pdf.cell(25, 8, "Cant.", 1, align="C")
    pdf.cell(32, 8, "P. Unit (S/)", 1, align="C")
    pdf.cell(33, 8, "Subtotal (S/)", 1, align="C")
    pdf.ln()

    pdf.set_font("Arial", "", 10)
    total = 0.0
    for _, row in items_df.iterrows():
        desc = str(row.get("Descripción", "")).strip()
        if desc:
            cant = float(row.get("Cantidad", 0) or 0)
            p_unit = float(row.get("Precio Unit. (S/)", 0) or 0)
            sub = cant * p_unit
            total += sub
            pdf.cell(100, 8, desc[:46], 1)
            pdf.cell(25, 8, f"{cant:g}", 1, align="C")
            pdf.cell(32, 8, f"{p_unit:.2f}", 1, align="R")
            pdf.cell(33, 8, f"{sub:.2f}", 1, align="R")
            pdf.ln()

    pdf.ln(3)
    pdf.set_font("Arial", "B", 11)
    pdf.cell(157, 8, "TOTAL ESTIMADO (S/):", 0, align="R")
    pdf.cell(33, 8, f"S/ {total:.2f}", 1, align="R")
    pdf.ln(10)

    if diagnostico:
        pdf.set_font("Arial", "B", 11)
        pdf.cell(0, 8, "Diagnostico / Detalle Tecnico:", ln=True)
        pdf.set_font("Arial", "", 10)
        texto_limpio = diagnostico.encode('latin-1', 'replace').decode('latin-1')
        pdf.multi_cell(0, 6, texto_limpio)

    return bytes(pdf.output())

# --- BARRA LATERAL: SESIÓN Y BUSCADOR ---
with st.sidebar:
    st.success(f"Taller: **{st.session_state.nombre_taller}**")
    if st.button("Cerrar Sesión"):
        st.session_state.autenticado = False
        st.rerun()
    
    st.divider()
    st.header("🔍 Buscar Historial por Placa")
    placa_busqueda = st.text_input("Ingresa Placa (Ej. ABC-123)").strip().upper()
    historial_df = pd.DataFrame()
    if placa_busqueda:
        historial_df = buscar_por_placa(placa_busqueda)
        if not historial_df.empty:
            st.success(f"{len(historial_df)} visita(s) encontrada(s).")
            st.dataframe(historial_df[["fecha", "kilometraje", "estado", "total"]], hide_index=True)
        else:
            st.info("Placa nueva (sin registros previos).")

ultimo_registro = historial_df.iloc[0] if not historial_df.empty else None

# --- ENCABEZADO PRINCIPAL ---
st.title(f"🚗 {st.session_state.nombre_taller} - Gestión y Diagnóstico Automotriz")
st.caption("Asistente inteligente y control para talleres de reparación.")

# --- PESTAÑAS PRINCIPALES (INCLUYE MANUAL FIJO COMO PESTAÑA 4) ---
tab1, tab2, tab3, tab4 = st.tabs(["🛠️ Diagnóstico y WhatsApp", "💰 Cotización y PDF", "📅 Historial y Recordatorios", "📖 Manual de Uso"])

# ==========================================
# PESTAÑA 1: DIAGNÓSTICO Y WHATSAPP
# ==========================================
with tab1:
    col1, col2 = st.columns(2)
    with col1:
        vehiculo = st.text_input(
            "Vehículo (Marca / Modelo)",
            value=ultimo_registro["vehiculo"] if ultimo_registro is not None else "",
            placeholder="Ej. Toyota Hilux"
        )
        placa = st.text_input(
            "Placa",
            value=placa_busqueda if placa_busqueda else "",
            placeholder="Ej. ABC-123"
        ).upper()
        cliente_nombre = st.text_input(
            "Nombre del Cliente",
            value=ultimo_registro["cliente_nombre"] if ultimo_registro is not None else "",
            placeholder="Ej. Juan Pérez"
        )
    with col2:
        kilometraje = st.text_input(
            "Kilometraje",
            value=str(ultimo_registro["kilometraje"]) if ultimo_registro is not None else "",
            placeholder="Ej. 97,000 km"
        )
        estado_vehiculo = st.selectbox(
            "Estado actual del vehículo",
            ["En revisión", "Esperando aprobación de presupuesto", "En reparación", "Listo para entrega"]
        )
        tipo_tarea = st.selectbox(
            "¿Qué necesitas?",
            [
                "Mensaje de WhatsApp para el cliente",
                "Diagnóstico de falla + Mantenimiento preventivo por km",
                "Orden de servicio / Mantenimiento",
                "Consulta general"
            ]
        )

    telefono_cliente = st.text_input(
        "Número de WhatsApp del cliente (Ej. +51999999999 o 999999999)",
        value=ultimo_registro["whatsapp"] if ultimo_registro is not None else "",
        placeholder="Opcional: para habilitar el botón directo"
    )
    detalle = st.text_area(
        "Síntomas, códigos OBD2 o trabajos a realizar",
        placeholder="Ej. P0300, pérdida de potencia al acelerar, testigo check engine encendido...",
        height=110
    )

    imagen_subida = st.file_uploader(
        "📸 Subir foto de escáner OBD2, testigo del tablero o fuga (opcional)",
        type=["jpg", "jpeg", "png"]
    )
    if imagen_subida is not None:
        st.image(imagen_subida, caption="Imagen adjunta para análisis", width=300)

    if st.button("Consultar al Mayordomo", type="primary", use_container_width=True):
        if not detalle.strip() and imagen_subida is None:
            st.warning("Escribe los síntomas, detalles o sube una foto antes de consultar.")
        else:
            prompt_completo = (
                f"Tarea solicitada: {tipo_tarea}\n"
                f"Estado del vehículo en taller: {estado_vehiculo}\n"
                f"Cliente: {cliente_nombre or 'Estimado cliente'}\n"
                f"Vehículo: {vehiculo or 'No especificado'} | Placa: {placa or 'N/A'} | Kilometraje: {kilometraje or 'No especificado'}\n"
                f"Detalle / Síntomas: {detalle or 'Revisar imagen adjunta'}\n"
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
            url_whatsapp = "https://wa.me/" + num_limpio + "?text=" + texto_codificado
            st.markdown(
                '<a href="' + url_whatsapp + '" target="_blank">'
                '<button style="background-color:#25D366; color:white; padding:12px 20px; border:none; border-radius:5px; font-size:16px; font-weight:bold; cursor:pointer; width:100%; margin-top:10px;">'
                '💬 Abrir WhatsApp con el mensaje listo'
                '</button></a>',
                unsafe_allow_html=True
            )

        st.divider()
        st.caption("También puedes copiar el texto directamente:")
        st.code(respuesta_actual, language=None)

# ==========================================
# PESTAÑA 2: COTIZACIÓN Y PDF
# ==========================================
with tab2:
    st.subheader("🧾 Armar Cotización / Orden de Servicio")
    st.caption("Agrega o edita filas directamente en la tabla. El total se calcula automáticamente.")

    if "items_cotizacion" not in st.session_state:
        st.session_state["items_cotizacion"] = pd.DataFrame([
            {"Descripción": "Escaneo electrónico OBD2 y diagnóstico", "Cantidad": 1, "Precio Unit. (S/)": 80.0},
            {"Descripción": "", "Cantidad": 1, "Precio Unit. (S/)": 0.0},
        ])

    df_editado = st.data_editor(
        st.session_state["items_cotizacion"],
        num_rows="dynamic",
        use_container_width=True
    )
    st.session_state["items_cotizacion"] = df_editado

    total_cotizacion = float((df_editado["Cantidad"].fillna(0) * df_editado["Precio Unit. (S/)"].fillna(0)).sum())
    st.metric("Total Estimado (S/)", f"S/ {total_cotizacion:,.2f}")

    col_pdf, col_save = st.columns(2)
    with col_pdf:
        diag_texto = st.session_state.get("ultima_respuesta", detalle)
        pdf_bytes = generar_pdf(placa, vehiculo, kilometraje, cliente_nombre, df_editado, diag_texto)
        st.download_button(
            label="📄 Descargar Cotización / Orden en PDF",
            data=pdf_bytes,
            file_name=f"Orden_{placa or 'Taller'}_{datetime.now().strftime('%Y%m%d')}.pdf",
            mime="application/pdf",
            use_container_width=True
        )
    with col_save:
        if st.button("💾 Guardar Servicio en Historial", type="primary", use_container_width=True):
            if placa.strip():
                guardar_servicio((
                    datetime.now().strftime("%Y-%m-%d %H:%M"),
                    placa.strip().upper(),
                    vehiculo,
                    kilometraje,
                    cliente_nombre,
                    telefono_cliente,
                    estado_vehiculo,
                    detalle,
                    st.session_state.get("ultima_respuesta", ""),
                    total_cotizacion
                ))
                st.success("✅ Servicio guardado correctamente en la base de datos del taller.")
            else:
                st.warning("⚠️ Ingresa la Placa en la Pestaña 1 para poder guardar el historial.")

# ==========================================
# PESTAÑA 3: HISTORIAL Y RECORDATORIOS
# ==========================================
with tab3:
    st.subheader("📅 Recordatorio de Próximo Mantenimiento")
    km_numeros = "".join(filter(str.isdigit, str(kilometraje)))
    km_actual_int = int(km_numeros) if km_numeros else 0
    proximo_km_texto = f"{km_actual_int + 5000:,} km" if km_actual_int > 0 else "en 5,000 km"
    proxima_fecha = (datetime.now() + timedelta(days=180)).strftime("%d/%m/%Y")

    st.info(f"Próximo servicio sugerido: **{proximo_km_texto}** o el **{proxima_fecha}** (lo que ocurra primero).")

    msg_recordatorio = (
        f"Hola {cliente_nombre or 'estimado cliente'}, te saludamos de {st.session_state.nombre_taller} 🔧. "
        f"Te recordamos que tu {vehiculo or 'vehículo'} {f'(Placa {placa})' if placa else ''} "
        f"está próximo a su mantenimiento preventivo ({proximo_km_texto} o fecha estimada {proxima_fecha}). "
        f"¿Deseas que te reservemos un espacio esta semana?"
    )
    msg_rec_editado = st.text_area("Mensaje de seguimiento postventa:", value=msg_recordatorio, height=110)

    if telefono_cliente.strip():
        num_limpio = "".join(filter(str.isdigit, telefono_cliente))
        if len(num_limpio) == 9:
            num_limpio = "51" + num_limpio
        url_rec = "https://wa.me/" + num_limpio + "?text=" + urllib.parse.quote(msg_rec_editado)
        st.markdown(
            '<a href="' + url_rec + '" target="_blank">'
            '<button style="background-color:#25D366; color:white; padding:10px 18px; border:none; border-radius:5px; font-size:15px; font-weight:bold; cursor:pointer; width:100%;">'
            '📲 Enviar Recordatorio por WhatsApp'
            '</button></a>',
            unsafe_allow_html=True
        )

    st.divider()
    st.subheader("🗂️ Registro General de Atenciones del Taller")
    conn = sqlite3.connect("taller.db")
    todos_df = pd.read_sql_query(
        "SELECT fecha, placa, vehiculo, kilometraje, cliente_nombre, estado, total FROM servicios ORDER BY id DESC",
        conn
    )
    conn.close()
    st.dataframe(todos_df, use_container_width=True, hide_index=True)

# ==========================================
# PESTAÑA 4: MANUAL DE USO DETALLADO
# ==========================================
with tab4:
    st.subheader("📖 Manual de Instrucciones - OSB Cars")
    st.caption("Guía oficial para el uso correcto de las herramientas de la plataforma.")
    
    st.markdown("""
    ### 1. 🛠️ Módulo de Diagnóstico y WhatsApp (IA)
    * **Datos del Vehículo:** Registra la placa, el kilometraje actual, la marca, modelo y el nombre de tu cliente. Si el vehículo ya tiene visitas anteriores, el sistema autocompletará los campos automáticamente.
    * **Síntomas o Códigos OBD2:** Escribe con claridad la falla reportada (ej. *P0300, marcha mínima inestable, humo negro*) o sube una fotografía del escáner o del tablero de instrumentos.
    * **Consultar al Mayordomo:** Presiona el botón de consulta para que la inteligencia artificial analice las posibles causas del problema y el mantenimiento preventivo recomendado.
    * **Envío al Cliente:** Revisa la respuesta generada, edítala si es necesario y haz clic en el botón verde de WhatsApp para enviarla de inmediato a tu cliente.

    ---

    ### 2. 🧾 Módulo de Cotización y Órdenes en PDF
    * **Tabla Interactiva de Costos:** Añade, edita o elimina filas para repuestos, accesorios y mano de obra. El sistema calcula los subtotales y el **Total General (S/)** de forma automática.
    * **Descarga de PDF:** Haz clic en **"📄 Descargar Cotización / Orden en PDF"** para obtener un documento con membrete formal listo para imprimir o compartir.
    * **Guardar en Historial:** Haz clic en **"💾 Guardar Servicio en Historial"** para registrar formalmente la atención vinculada a la placa del vehículo.

    ---

    ### 3. 📅 Módulo de Historial y Recordatorios
    * **Buscador por Placa:** En la barra lateral izquierda, ingresa cualquier número de placa para consultar al instante todas las reparaciones previas realizadas en tu taller.
    * **Postventa Automática:** Aprovecha el generador de mensajes de mantenimiento preventivo (calculado por kilometraje o tiempo) para mantener el contacto con tus clientes y asegurar su regreso.

    ---

    ### 4. 💳 Renovación y Membresía
    * Una vez concluidos tus **5 días de prueba gratis**, accede a la pestaña de pagos al iniciar sesión.
    * Escanea los códigos QR de **Prexpe** o **Dale** para abonar la cuota mensual de **S/ 500.00**.
    * Envía tu comprobante de pago al número de soporte **981 611 813** para que tu cuenta sea extendida por 30 días de forma inmediata.
    """)
