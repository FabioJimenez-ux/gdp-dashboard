# app.py - VERSIÓN 1 (antes de la revisión con IA del Ejercicio T4-B)
# Construida a partir del output del prompt específico (T4-A), con las correcciones del estudiante.
# Se conserva para documentar qué cambió tras la revisión.

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

st.set_page_config(page_title="Energía mundial", layout="wide")
st.title("¿Con qué produce electricidad el mundo?")
st.write("Global Power Plant Database: 28.661 plantas de generación eléctrica en 164 países.")

RENOVABLES = ["Hydro", "Solar", "Wind", "Biomass", "Geothermal", "Wave and Tidal"]
FOSILES = ["Coal", "Gas", "Oil", "Petcoke"]
NOMBRES = {"Hydro": "Hidroeléctrica", "Wind": "Eólica", "Coal": "Carbón", "Oil": "Petróleo",
           "Biomass": "Biomasa", "Waste": "Residuos", "Geothermal": "Geotérmica",
           "Storage": "Almacenamiento", "Other": "Otra", "Cogeneration": "Cogeneración",
           "Petcoke": "Coque de petróleo", "Wave and Tidal": "Olas y mareas"}
COLORES = {"Renovable": "#2E8B57", "Fósil": "#8B4513", "Nuclear": "#6A5ACD", "Otra": "#A9A9A9"}
ORDEN = ["Renovable", "Fósil", "Nuclear", "Otra"]


@st.cache_data
def cargar():
    df = pd.read_csv("global_power_plant_database.csv", low_memory=False)
    df = df.dropna(subset=["fuel1"])
    df["categoria"] = "Otra"
    df.loc[df["fuel1"].isin(RENOVABLES), "categoria"] = "Renovable"
    df.loc[df["fuel1"].isin(FOSILES), "categoria"] = "Fósil"
    df.loc[df["fuel1"] == "Nuclear", "categoria"] = "Nuclear"
    df["combustible"] = df["fuel1"].replace(NOMBRES)
    return df


df = cargar()

# ---------------- Sidebar ----------------
st.sidebar.header("Filtros")
categorias = st.sidebar.multiselect("Categoría de energía", ORDEN, default=ORDEN)
paises = st.sidebar.multiselect("País", sorted(df["country_long"].unique()))
cap = st.sidebar.slider("Capacidad (MW)", 0.0, 22500.0, (0.0, 22500.0))
anios = st.sidebar.slider("Año de puesta en marcha", 1896, 2018, (1896, 2018))
sin_anio = st.sidebar.checkbox("Incluir plantas sin año", value=True)

f = df[df["categoria"].isin(categorias)]
f = f[f["capacity_mw"].between(cap[0], cap[1])]
if paises:
    f = f[f["country_long"].isin(paises)]
if sin_anio:
    f = f[f["commissioning_year"].between(anios[0], anios[1]) | f["commissioning_year"].isna()]
else:
    f = f[f["commissioning_year"].between(anios[0], anios[1])]

# ---------------- Exploración ----------------
st.header("Exploración de datos")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Registros", len(f))
c2.metric("Capacidad media (MW)", round(f["capacity_mw"].mean(), 1))
c3.metric("Desviación estándar (MW)", round(f["capacity_mw"].std(), 1))
c4.metric("Capacidad total (GW)", round(f["capacity_mw"].sum() / 1000, 1))
st.dataframe(f[["name", "country_long", "combustible", "categoria", "capacity_mw", "commissioning_year"]])

# ---------------- Visualizaciones ----------------
st.header("Visualizaciones")
col1, col2 = st.columns(2)
with col1:
    fig, ax = plt.subplots(figsize=(7, 6))
    sns.countplot(data=f, y="combustible", order=f["combustible"].value_counts().index,
                  hue="categoria", palette=COLORES, dodge=False, ax=ax)
    ax.set_title("Número de plantas por combustible principal")
    ax.set_xlabel("Número de plantas")
    ax.set_ylabel("Combustible")
    st.pyplot(fig)
with col2:
    fig, ax = plt.subplots(figsize=(7, 6))
    cap_cat = f.groupby("categoria")["capacity_mw"].sum()
    ax.pie(cap_cat, labels=cap_cat.index, autopct="%1.1f%%",
           colors=[COLORES[c] for c in cap_cat.index])
    ax.set_title("Proporción de la capacidad instalada por categoría")
    st.pyplot(fig)

col3, col4 = st.columns(2)
with col3:
    fig, ax = plt.subplots(figsize=(7, 5))
    sns.boxplot(data=f, x="categoria", y="capacity_mw", hue="categoria", palette=COLORES, ax=ax)
    ax.set_yscale("log")
    ax.set_title("Distribución de la capacidad por categoría (escala log)")
    ax.set_xlabel("Categoría")
    ax.set_ylabel("Capacidad (MW)")
    st.pyplot(fig)
with col4:
    top = f.groupby("country_long")["capacity_mw"].sum().nlargest(8).index
    pc = f[f["country_long"].isin(top)].groupby(["country_long", "categoria"])["capacity_mw"].sum() / 1000
    fig, ax = plt.subplots(figsize=(7, 5))
    sns.barplot(data=pc.reset_index(), y="country_long", x="capacity_mw", hue="categoria",
                order=top, palette=COLORES, ax=ax)
    ax.set_title("Capacidad de los 8 países principales por categoría")
    ax.set_xlabel("Capacidad (GW)")
    ax.set_ylabel("País")
    st.pyplot(fig)

anual = (f[f["commissioning_year"].between(1970, 2017)]
         .assign(anio=lambda d: d["commissioning_year"].round())
         .groupby(["anio", "categoria"])["capacity_mw"].sum().unstack(fill_value=0) / 1000)
fig, ax = plt.subplots(figsize=(13, 4))
anual.plot(ax=ax, color=[COLORES[c] for c in anual.columns])
ax.set_title("Capacidad añadida por año según categoría")
ax.set_xlabel("Año")
ax.set_ylabel("GW")
st.pyplot(fig)

# ---------------- Validación estadística ----------------
st.header("Validación estadística")
fos = f.loc[f["categoria"] == "Fósil", "capacity_mw"]
ren = f.loc[f["categoria"] == "Renovable", "capacity_mw"]
t, p = stats.ttest_ind(fos, ren, equal_var=False)
st.write(f"Prueba t de Welch: t = {t:.3f}, p-value = {p:.3e}")
if p < 0.05:
    st.success(f"Se rechaza H0: la capacidad media fósil ({fos.mean():.0f} MW) es significativamente "
               f"distinta de la renovable ({ren.mean():.0f} MW).")
else:
    st.warning("No se rechaza H0.")

tabla = pd.crosstab(f["categoria"], np.where(f["commissioning_year"] < 2000, "Antes de 2000", "Desde 2000"))
chi2, p_chi, gl, _ = stats.chi2_contingency(tabla)
st.write(f"Chi-cuadrado categoría vs. periodo: chi2 = {chi2:.2f}, gl = {gl}, p-value = {p_chi:.3e}")

# ---------------- Hallazgos ----------------
st.header("Hallazgos")
st.markdown("""
**¿Qué analicé?** Una base pública con casi 29.000 plantas eléctricas de 164 países: su fuente,
su tamaño (capacidad en MW) y el año en que empezaron a operar.

**¿Qué encontré?** Dos de cada tres plantas son renovables, pero solo el 26 % de la capacidad lo es;
los fósiles aportan el 66 %. Las plantas fósiles son en promedio unas 6 veces más grandes (diferencia
significativa, p < 0,05). Las solares y eólicas pasan del 1,7 % de las plantas construidas antes de 2000
al 45 % de las construidas después. La capacidad y la generación estimada tienen una correlación de 0,91.

**¿Qué significa?** La transición energética avanza en número de proyectos, pero no tanto en capacidad.

**¿Qué se recomendaría?** Medir el avance por capacidad y no por número de plantas, priorizar el
reemplazo de grandes centrales fósiles y mejorar la calidad de los datos.
""")
