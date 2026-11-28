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
ADMIN_WHATSAPP = "51999999999"  # ⚠️ Reemplaza con tu número real de WhatsApp (sin el signo +)
PRECIO_SUSCRIPCION = 500.0     # Monto mensual en Soles (S/)

# --- SISTEMA DE LOGIN Y CONTROL DE SUSCRIPCIÓN ---
if "autenticado" not in st.session_state:
    st.session_state.autenticado = False
    st.session_state.usuario_actual = ""
    st.session_state.nombre_taller = ""

if not st.session_state.autenticado:
    st.title("🔐 Acceso Comercial - OSB Cars SaaS")
    st.caption("Plataforma exclusiva para talleres mecánicos afiliados.")
    
    tab_login, tab_registro, tab_pago = st.tabs(["Iniciar Sesión", "Registrar Nuevo Taller", "💳 Pagar / Renovar Membresía"])

    with tab_login:
        user_input = st.text_input("Usuario del Taller")
        pass_input = st.text_input("Contraseña", type="password")
        if st.button("Iniciar Sesión", type="primary"):
            # Acceso maestro directo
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
                                st.warning(f"⚠️ Tu suscripción venció el {fecha_exp.strftime('%d/%m/%Y')}. Ve a la pestaña 'Pagar / Renovar' para actualizar tu membresía.")
                            else:
                                st.session_state.autenticado = True
                                st.session_state.usuario_actual = cuenta["usuario"]
                                st.session_state.nombre_taller = cuenta.get("nombre_taller", "Taller")
                                st.rerun()
                        else:
                            st.warning("⏳ Tu cuenta está pendiente de activación. Realiza el pago en la pestaña 'Pagar / Renovar'.")
                    else:
                        st.error("❌ Usuario o contraseña incorrectos.")
                except Exception as e:
                    st.error(f"Error de conexión: {e}")

    with tab_registro:
        st.subheader("Solicita tu cuenta comercial")
        nuevo_taller = st.text_input("Nombre de tu Taller")
        nuevo_tel = st.text_input("WhatsApp de contacto")
        nuevo_user = st.text_input("Crea un Usuario (sin espacios)")
        nueva_pass = st.text_input("Crea una Contraseña", type="password")
        
        if st.button("Registrarme", type="primary"):
            if nuevo_taller and nuevo_user and nueva_pass:
                try:
                    supabase.table("usuarios_talleres").insert({
                        "usuario": nuevo_user.strip().lower(),
                        "password": nueva_pass,
                        "nombre_taller": nuevo_taller,
                        "telefono": nuevo_tel,
                        "activo": False
                    }).execute()
                    st.success("✅ ¡Registro exitoso! Ve a la pestaña 'Pagar / Renovar' para realizar tu pago y activar tu cuenta.")
                except Exception:
                    st.error("⚠️ Ese nombre de usuario ya existe. Intenta con otro.")
            else:
                st.warning("Por favor completa todos los campos obligatorios.")

    with tab_pago:
        st.subheader(f"💳 Suscripción OSB Cars - S/ {PRECIO_SUSCRIPCION:.2f} / mes")
        st.markdown("""
            Mantén tu taller conectado con herramientas de diagnóstico y gestión ilimitadas. Escanea tus códigos QR para realizar tu pago mensual:
        """)
        
        # Dos columnas para Prexpe y Dale con los nombres exactos de tus archivos
        col_qr1, col_qr2 = st.columns(2)
        
        with col_qr1:
            try:
                st.image("mi_qr_Prexpe.png", caption="Prexpe - OSB Cars", width=220)
            except:
                st.info("📲 No se encontró 'mi_qr_Prexpe.png' en GitHub")
                
        with col_qr2:
            try:
                st.image("mi_qr_Dale.png", caption="Dale - OSB Cars", width=220)
            except:
                st.info("📲 No se encontró 'mi_qr_Dale.png' en GitHub")

        st.divider()
        st.subheader("Adjuntar Comprobante")
        taller_pago = st.text_input("Nombre de tu Taller o Usuario registrado")
        
        msg_voucher = urllib.parse.quote(
            f"Hola, acabo de realizar el pago de mi suscripción mensual (S/ {PRECIO_SUSCRIPCION}) para el taller '{taller_pago}'. Adjunto mi comprobante."
        )
        url_ws_pago = f"
