# Output de Claude (Anthropic) al PROMPT ESPECÍFICO del Ejercicio T4-A.
# Se guarda sin modificar para documentar la comparación.

import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats

st.set_page_config(page_title="Energía mundial: renovables vs. fósiles", layout="wide")
st.title("¿Con qué produce electricidad el mundo? – Global Power Plant Database")

RENOVABLES = ["Hydro", "Solar", "Wind", "Biomass", "Geothermal", "Wave and Tidal"]
FOSILES = ["Coal", "Gas", "Oil", "Petcoke"]


@st.cache_data
def cargar():
    df = pd.read_csv("global_power_plant_database.csv", low_memory=False)
    df = df.dropna(subset=["fuel1"])
    df["categoria"] = np.where(df["fuel1"].isin(RENOVABLES), "Renovable",
                      np.where(df["fuel1"].isin(FOSILES), "Fósil",
                      np.where(df["fuel1"] == "Nuclear", "Nuclear", "Otra")))
    return df


df = cargar()

# ---------------- Sidebar ----------------
st.sidebar.header("Filtros")
categoria = st.sidebar.selectbox("Categoría de energía",
                                 ["Todas", "Renovable", "Fósil", "Nuclear", "Otra"])
cap_min, cap_max = st.sidebar.slider("Capacidad (MW)", 0.0, float(df["capacity_mw"].max()),
                                     (0.0, float(df["capacity_mw"].max())))
anio_min, anio_max = st.sidebar.slider("Año de puesta en marcha", 1896, 2018, (1896, 2018))

f = df[df["capacity_mw"].between(cap_min, cap_max)]
f = f[f["commissioning_year"].between(anio_min, anio_max)]
if categoria != "Todas":
    f = f[f["categoria"] == categoria]

# ---------------- Exploración ----------------
st.header("Exploración de datos")
c1, c2, c3 = st.columns(3)
c1.metric("Registros", len(f))
c2.metric("Capacidad media (MW)", round(f["capacity_mw"].mean(), 1))
c3.metric("Desviación estándar (MW)", round(f["capacity_mw"].std(), 1))
st.dataframe(f[["name", "country_long", "fuel1", "categoria", "capacity_mw", "commissioning_year"]])

# ---------------- Visualizaciones ----------------
st.header("Visualizaciones")
col1, col2 = st.columns(2)
with col1:
    fig, ax = plt.subplots()
    sns.countplot(data=f, y="fuel1", order=f["fuel1"].value_counts().index, ax=ax)
    ax.set_title("Número de plantas por combustible")
    st.pyplot(fig)
with col2:
    fig, ax = plt.subplots()
    sns.boxplot(data=f, x="categoria", y="capacity_mw", ax=ax)
    ax.set_yscale("log")
    ax.set_title("Capacidad por categoría")
    st.pyplot(fig)

fig, ax = plt.subplots(figsize=(10, 4))
f.groupby("commissioning_year")["capacity_mw"].sum().plot(ax=ax)
ax.set_title("Capacidad añadida por año")
st.pyplot(fig)

# ---------------- Prueba estadística ----------------
st.header("Validación estadística")
fos = f[f["categoria"] == "Fósil"]["capacity_mw"]
ren = f[f["categoria"] == "Renovable"]["capacity_mw"]
t, p = stats.ttest_ind(fos, ren, equal_var=False)
st.write(f"t = {t:.2f}, p = {p:.4f}")
if p < 0.05:
    st.success("La diferencia de capacidad entre plantas fósiles y renovables es estadísticamente significativa.")
else:
    st.info("No hay evidencia de diferencia significativa.")

# ---------------- Hallazgos ----------------
st.header("Hallazgos")
st.markdown("""
**¿Qué analicé?** Una base con más de 28.000 plantas eléctricas del mundo.

**¿Qué encontré?** La mayoría de plantas son renovables, pero la mayor capacidad es fósil.

**¿Qué significa?** Las plantas renovables son más pequeñas.

**¿Qué se recomendaría?** Seguir invirtiendo en renovables.
""")
