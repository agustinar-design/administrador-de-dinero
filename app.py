import streamlit as st
import pandas as pd
import plotly.express as px
import json
import os
from datetime import datetime
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch

# ---------------- CONFIG ----------------
st.set_page_config(page_title="Administrador de Dinero", layout="wide")
st.title("💸 Administrador de Dinero")
st.write("Control mensual de gastos")

DATA_FILE = "datos_mensuales.json"
PRESUPUESTO_FILE = "presupuesto_mensual.json"

# ---------------- CARGAR ARCHIVO ----------------
if os.path.exists(DATA_FILE):
    with open(DATA_FILE, "r") as f:
        datos = json.load(f)
else:
    datos = {}

if os.path.exists(PRESUPUESTO_FILE):
    with open(PRESUPUESTO_FILE, "r") as f:
        presupuestos = json.load(f)
else:
    presupuestos = {}

# ---------------- SELECCIÓN MES/AÑO ----------------
st.subheader("Seleccionar período")

mes = st.selectbox(
    "Mes",
    list(range(1, 13)),
    index=datetime.now().month - 1
)

anio = st.selectbox(
    "Año",
    [2025, 2026, 2027],
    index=1
)

clave_mes = f"{anio}-{mes:02d}"

if clave_mes not in datos:
    datos[clave_mes] = []

if clave_mes not in presupuestos:
    presupuestos[clave_mes] = 0

# ---------------- CONFIGURAR PRESUPUESTO ----------------
st.subheader("Presupuesto límite mensual")

presupuesto_texto = st.text_input(
    f"Presupuesto límite para {mes:02d}/{anio} (ej: 200000 o 200.000)",
    value=str(presupuestos[clave_mes])
)

presupuesto = None
if presupuesto_texto:
    limpio = presupuesto_texto.replace(".", "").replace(",", "")
    if limpio.isdigit():
        presupuesto = int(limpio)
    else:
        st.warning("Ingresá solo números para el presupuesto")

if st.button("Guardar Presupuesto"):
    if presupuesto is not None:
        presupuestos[clave_mes] = presupuesto
        with open(PRESUPUESTO_FILE, "w") as f:
            json.dump(presupuestos, f)
        st.success(f"Presupuesto guardado: ${presupuesto:,}")
    else:
        st.error("No se pudo guardar el presupuesto. Revisá el valor ingresado")

# ---------------- FORMULARIO ----------------
st.subheader("Agregar gasto")

descripcion = st.text_input("Descripción")

categoria = st.selectbox(
    "Categoría",
    ["Comida", "Transporte", "Ropa", "Entretenimiento",
     "Golosinas", "Servicios", "Otros"]
)

monto_texto = st.text_input("Monto (ej: 24000 o 24.000)")

monto = None
if monto_texto:
    monto_limpio = monto_texto.replace(".", "").replace(",", "")
    if monto_limpio.isdigit():
        monto = int(monto_limpio)
    else:
        st.warning("Ingresá solo números")

if st.button("Guardar gasto"):
    if descripcion and monto is not None:
        nuevo = {
            "descripcion": descripcion,
            "categoria": categoria,
            "monto": monto
        }
        datos[clave_mes].append(nuevo)
        with open(DATA_FILE, "w") as f:
            json.dump(datos, f)
        st.success("Gasto guardado correctamente ✅")
        st.rerun()
    else:
        st.error("Completá los campos correctamente")

# ---------------- MOSTRAR DATOS DEL MES ----------------
gastos_mes = datos[clave_mes]

if gastos_mes:
    df = pd.DataFrame(gastos_mes)

    st.subheader(f"Resumen {mes:02d}/{anio}")
    st.dataframe(df)

    total = df["monto"].sum()
    st.subheader("Editar o eliminar gastos")

    for i, gasto in enumerate(gastos_mes):
        col1, col2, col3, col4, col5 = st.columns([3, 2, 2, 1, 1])

        # Mostrar los datos
        with col1:
            st.write(gasto["descripcion"])
        with col2:
            st.write(gasto["categoria"])
        with col3:
            st.write(f"${gasto['monto']:,}")

        # Botón de editar
        with col4:
            if st.button("✏️", key=f"editar_{i}"):
                descripcion_nueva = st.text_input("Descripción", value=gasto["descripcion"], key=f"desc_edit_{i}")
                categoria_nueva = st.selectbox(
                    "Categoría",
                    ["Comida", "Transporte", "Ropa", "Entretenimiento",
                     "Golosinas", "Servicios", "Otros"],
                    index=["Comida","Transporte","Ropa","Entretenimiento","Golosinas","Servicios","Otros"].index(gasto["categoria"]),
                    key=f"cat_edit_{i}"
                )
                monto_nuevo_texto = st.text_input("Monto", value=f"{gasto['monto']:,}", key=f"monto_edit_{i}")

                monto_nuevo = None
                if monto_nuevo_texto:
                    limpio = monto_nuevo_texto.replace(".", "").replace(",", "")
                    if limpio.isdigit():
                        monto_nuevo = int(limpio)

                if st.button("Guardar cambios", key=f"guardar_edit_{i}"):
                    if descripcion_nueva and categoria_nueva and monto_nuevo is not None:
                        datos[clave_mes][i]["descripcion"] = descripcion_nueva
                        datos[clave_mes][i]["categoria"] = categoria_nueva
                        datos[clave_mes][i]["monto"] = monto_nuevo
                        with open(DATA_FILE, "w") as f:
                            json.dump(datos, f)
                        st.success("Gasto editado correctamente ✅")
                        st.experimental_rerun()

        # Botón de eliminar con checkbox de confirmación
        with col5:
            eliminar_confirm = st.checkbox(f"Eliminar '{gasto['descripcion']}'?", key=f"confirm_{i}")
            if eliminar_confirm:
                if st.button("✔️ Confirmar", key=f"eliminar_{i}"):
                    datos[clave_mes].pop(i)
                    with open(DATA_FILE, "w") as f:
                        json.dump(datos, f)
                    st.success("Gasto eliminado ✅")
                    st.experimental_rerun()

# ---------------- MOSTRAR TOTAL CON COLORES SEGÚN PRESUPUESTO ----------------
presupuesto_mes = presupuestos.get(clave_mes, None)

st.subheader("Presupuesto y total del mes")
col_presupuesto, col_total = st.columns(2)

with col_presupuesto:
    presupuesto_texto2 = st.text_input(
        "Presupuesto límite del mes",
        f"{presupuesto_mes:,}" if presupuesto_mes else "",
        key=f"presupuesto_{clave_mes}"
    )
    presupuesto_val = None
    if presupuesto_texto2:
        limpio = presupuesto_texto2.replace(".", "").replace(",", "")
        if limpio.isdigit():
            presupuesto_val = int(limpio)
        else:
            st.warning("Ingresá solo números en presupuesto")

    if st.button("Guardar presupuesto", key=f"guardar_presupuesto_{clave_mes}"):
        if presupuesto_val is not None:
            presupuestos[clave_mes] = presupuesto_val
            with open(PRESUPUESTO_FILE, "w") as f:
                json.dump(presupuestos, f)
            st.success("Presupuesto guardado ✅")
            st.experimental_rerun()

with col_total:
    # Color según presupuesto
    color = "green"
    if presupuesto_mes:
        if total > presupuesto_mes:
            color = "red"
        elif total >= 0.8 * presupuesto_mes:
            color = "orange"
    
    # Mostrar total de forma compatible con móviles
    total_mostrado = total if total is not None else 0
    st.markdown(
        f"**Total Gastado del Mes:** "
        f"<span style='color:{color}; font-size:24px;'>${'{:,}'.format(total_mostrado)}</span>",
        unsafe_allow_html=True
    )

    # Gráfico de pastel
    fig = px.pie(df, names="categoria", values="monto")
    st.plotly_chart(fig, use_container_width=True, key=str(id(fig)))

    

# ---------------- EXPORTAR PDF Y BORRAR MES ----------------
col1, col2 = st.columns(2)

with col1:
    if st.button("Exportar PDF del Mes"):
        file_name = f"Reporte_{clave_mes}.pdf"
        doc = SimpleDocTemplate(file_name)
        elements = []
        estilo = ParagraphStyle(name='Titulo', fontSize=18, textColor=colors.HexColor("#6A0DAD"))
        elements.append(Paragraph(f"Reporte Financiero {mes:02d}/{anio}", estilo))
        elements.append(Spacer(1, 0.4 * inch))
        tabla = [["Descripción", "Categoría", "Monto"]]
        for _, row in df.iterrows():
            tabla.append([row["descripcion"], row["categoria"], f"${row['monto']:,}"])
        tabla.append(["", "TOTAL", f"${total:,}"])
        table = Table(tabla)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#6A0DAD")),
            ('TEXTCOLOR',(0,0),(-1,0),colors.white),
            ('GRID', (0,0), (-1,-1), 0.5, colors.grey),
            ('ALIGN', (2,1), (2,-1), 'RIGHT'),
        ]))
        elements.append(table)
        doc.build(elements)
        with open(file_name, "rb") as f:
            st.download_button("Descargar Reporte", f, file_name=file_name, mime="application/pdf")

with col2:
    if st.button("Borrar gastos de este mes"):
        datos[clave_mes] = []
        with open(DATA_FILE, "w") as f:
            json.dump(datos, f)
        st.success("Mes reiniciado")

# ---------------- RESUMEN ANUAL ----------------
st.subheader("Resumen anual automático")
df_anual = []
for mes_clave, gastos in datos.items():
    for gasto in gastos:
        gasto_copy = gasto.copy()
        gasto_copy["mes"] = mes_clave
        df_anual.append(gasto_copy)

if df_anual:
    df_anual_df = pd.DataFrame(df_anual)
    total_anual = df_anual_df["monto"].sum()
    st.markdown(f"**Total Gastado en el Año:** <span style='color:purple; font-size:20px;'>${total_anual:,}</span>", unsafe_allow_html=True)
    st.dataframe(df_anual_df)
    # ---------------- BACKUP Y RESTAURACIÓN ----------------
st.subheader("Backup de Datos")

col_backup1, col_backup2 = st.columns(2)

# EXPORTAR
with col_backup1:
    backup_data = {
        "datos": datos,
        "presupuestos": presupuestos
    }

    st.download_button(
        label="📤 Descargar Backup Completo",
        data=json.dumps(backup_data, indent=4),
        file_name="backup_administrador_dinero.json",
        mime="application/json",
        key="download_backup_unico"
    )

# IMPORTAR
with col_backup2:
    uploaded_file = st.file_uploader(
        "📥 Importar Backup",
        type="json",
        key="upload_backup_unico"
    )

    if uploaded_file is not None:
        try:
            contenido = json.load(uploaded_file)

            datos_actualizados = contenido.get("datos", {})
            presupuestos_actualizados = contenido.get("presupuestos", {})

            with open(DATA_FILE, "w") as f:
                json.dump(datos_actualizados, f)

            with open(PRESUPUESTO_FILE, "w") as f:
                json.dump(presupuestos_actualizados, f)

            st.success("Backup restaurado correctamente ✅")
            st.info("Refrescá la página para ver los cambios.")

        except Exception:
            st.error("Error al importar el archivo. Verificá que sea un backup válido.")
