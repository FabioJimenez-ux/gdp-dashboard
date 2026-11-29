"""
Dashboard: ¿Con qué produce electricidad el mundo?
Comunicación de resultados del EDA (Tarea 3) sobre el Global Power Plant Database.

Autor: Renan Fabio Jimenez Jimenez - Grupo 203238834_3
Curso: Programación para el análisis de datos (203238834) - UNAD, 2026
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import streamlit as st
from matplotlib.ticker import FuncFormatter
from scipy import stats

# ---------------------------------------------------------------------------
# Configuración general (debe ser la primera instrucción de Streamlit)
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Energía mundial: renovables vs. fósiles",
    page_icon="⚡",
    layout="wide",
)
sns.set_theme(style="whitegrid")

# Ruta relativa al propio app.py: funciona sin importar desde qué carpeta se ejecute
RUTA_DATOS = Path(__file__).parent / "global_power_plant_database.csv"

RENOVABLES = ["Hydro", "Solar", "Wind", "Biomass", "Geothermal", "Wave and Tidal"]
FOSILES = ["Coal", "Gas", "Oil", "Petcoke"]

# Nombres de combustible en español para una audiencia no técnica
NOMBRES_FUEL = {
    "Hydro": "Hidroeléctrica", "Solar": "Solar", "Wind": "Eólica", "Gas": "Gas",
    "Coal": "Carbón", "Oil": "Petróleo", "Biomass": "Biomasa", "Waste": "Residuos",
    "Nuclear": "Nuclear", "Geothermal": "Geotérmica", "Storage": "Almacenamiento",
    "Other": "Otra", "Cogeneration": "Cogeneración", "Petcoke": "Coque de petróleo",
    "Wave and Tidal": "Olas y mareas",
}

# Misma paleta de la Tarea 3: verde renovable, marrón fósil, morado nuclear, gris otra
COLORES = {"Renovable": "#2E8B57", "Fósil": "#8B4513", "Nuclear": "#6A5ACD", "Otra": "#A9A9A9"}
ORDEN = ["Renovable", "Fósil", "Nuclear", "Otra"]

# Puntos de corte "redondos" para el filtro de tamaño (la capacidad es muy asimétrica)
CORTES_MW = [1, 5, 10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000, 22500]


# ---------------------------------------------------------------------------
# Carga y preparación de datos (misma limpieza de la Tarea 3)
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner="Cargando datos de plantas eléctricas…")
def cargar_datos(ruta: Path) -> pd.DataFrame:
    df = pd.read_csv(ruta, low_memory=False)
    df = df.dropna(subset=["fuel1"])  # 3 filas sin combustible principal

    # 17 plantas con coordenadas imposibles -> se dejan como faltantes
    invalidas = (df["latitude"].abs() > 90) | (df["longitude"].abs() > 180)
    df.loc[invalidas, ["latitude", "longitude"]] = np.nan

    df["categoria"] = np.select(
        [df["fuel1"].isin(RENOVABLES), df["fuel1"].isin(FOSILES), df["fuel1"].eq("Nuclear")],
        ["Renovable", "Fósil", "Nuclear"],
        default="Otra",
    )
    df["combustible"] = df["fuel1"].map(NOMBRES_FUEL).fillna(df["fuel1"])
    df["anio"] = df["commissioning_year"].round().astype("Int64")

    columnas = ["name", "country_long", "combustible", "categoria", "capacity_mw",
                "anio", "estimated_generation_gwh", "latitude", "longitude"]
    return df[columnas].rename(columns={
        "name": "Planta", "country_long": "País", "combustible": "Combustible",
        "categoria": "Categoría", "capacity_mw": "Capacidad (MW)", "anio": "Año de inicio",
        "estimated_generation_gwh": "Generación estimada (GWh/año)",
        "latitude": "lat", "longitude": "lon",
    })


def formato_miles(x, _pos=None):
    """Separador de miles con punto, como se escribe en español."""
    return f"{x:,.0f}".replace(",", ".")


def num(x, dec=0):
    """Número en formato español: 1.234,5"""
    txt = f"{x:,.{dec}f}"
    return txt.replace(",", "X").replace(".", ",").replace("X", ".")


@st.cache_data
def prueba_t(fosil: pd.Series, renovable: pd.Series) -> tuple[float, float]:
    """Prueba t de Welch (varianzas distintas), la misma de la Tarea 3, Parte 1."""
    res = stats.ttest_ind(fosil, renovable, equal_var=False)
    return float(res.statistic), float(res.pvalue)


@st.cache_data
def prueba_chi2(tabla: pd.DataFrame) -> tuple[float, float, int]:
    chi2, p, gl, _ = stats.chi2_contingency(tabla)
    return float(chi2), float(p), int(gl)


datos = cargar_datos(RUTA_DATOS)
ANIO_MIN = int(datos["Año de inicio"].min())
ANIO_MAX = int(datos["Año de inicio"].max())

# ---------------------------------------------------------------------------
# Sidebar: filtros
# ---------------------------------------------------------------------------
FILTROS_DEFECTO = {
    "f_categorias": ORDEN,
    "f_combustibles": [],
    "f_paises": [],
    "f_anios": (ANIO_MIN, ANIO_MAX),
    "f_sin_anio": True,
}


def restablecer_filtros():
    for clave, valor in FILTROS_DEFECTO.items():
        st.session_state[clave] = valor
    st.session_state.pop("f_capacidad", None)  # vuelve a su valor por defecto


for clave, valor in FILTROS_DEFECTO.items():
    st.session_state.setdefault(clave, valor)

with st.sidebar:
    st.header("🎛️ Filtros")
    st.caption("Todos los números y gráficos se actualizan con estos filtros.")

    categorias = st.multiselect(
        "Tipo de energía", ORDEN, key="f_categorias",
        help="Renovable: agua, sol, viento, biomasa, geotermia. Fósil: carbón, gas, petróleo.",
    )
    opciones_comb = sorted(datos.loc[datos["Categoría"].isin(categorias), "Combustible"].unique())
    st.session_state["f_combustibles"] = [c for c in st.session_state["f_combustibles"]
                                          if c in opciones_comb]
    combustibles = st.multiselect(
        "Fuente específica (opcional)", opciones_comb, key="f_combustibles",
        placeholder="Todas las fuentes del tipo elegido",
    )
    paises_top = datos.groupby("País")["Capacidad (MW)"].sum().sort_values(ascending=False).index
    paises = st.multiselect(
        "País (opcional)", paises_top, key="f_paises",
        placeholder="Todos los países (ordenados por capacidad)",
    )

    st.divider()
    capacidad = st.select_slider(
        "Tamaño de la planta (MW)", options=CORTES_MW, key="f_capacidad",
        value=(CORTES_MW[0], CORTES_MW[-1]),
        format_func=formato_miles,
        help="MW = megavatios: la potencia máxima que puede entregar la planta. "
             "Se usan cortes redondos porque la mayoría de plantas son pequeñas "
             "y unas pocas son gigantes.",
    )
    anios = st.slider(
        "Año de puesta en marcha", min_value=ANIO_MIN, max_value=ANIO_MAX, key="f_anios",
        help="Año en que la planta empezó a operar.",
    )
    incluir_sin_anio = st.checkbox(
        "Incluir plantas sin año registrado", key="f_sin_anio",
        help="Casi la mitad de las plantas (48 %) no tiene año de puesta en marcha.",
    )

    st.button("↺ Restablecer filtros", on_click=restablecer_filtros, width="stretch")

    st.divider()
    st.caption("Fuente: Global Power Plant Database v1.2.0 — World Resources Institute (2019).")

# Aplicación de todos los filtros en una sola máscara booleana
mascara = (
    datos["Categoría"].isin(categorias)
    & datos["Capacidad (MW)"].between(*capacidad)
)
if combustibles:
    mascara &= datos["Combustible"].isin(combustibles)
if paises:
    mascara &= datos["País"].isin(paises)
en_rango = datos["Año de inicio"].between(*anios).fillna(False).astype(bool)
mascara &= (en_rango | datos["Año de inicio"].isna()) if incluir_sin_anio else en_rango

df_f = datos[mascara]

# ---------------------------------------------------------------------------
# Encabezado
# ---------------------------------------------------------------------------
st.title("⚡ ¿Con qué produce electricidad el mundo?")
st.markdown(
    "Análisis de **28.661 plantas de generación eléctrica en 164 países** "
    "(*Global Power Plant Database*). ¿Cuánta de la capacidad instalada es **renovable** "
    "y cuánta **fósil**? ¿Las plantas nuevas están cambiando esa proporción?"
)

if df_f.empty:
    st.warning("Ninguna planta cumple los filtros elegidos. Amplíe los filtros o pulse "
               "**Restablecer filtros** en la barra lateral.")
    st.stop()

st.caption(f"Mostrando **{num(len(df_f))}** de {num(len(datos))} plantas según los filtros activos.")

tab_exp, tab_vis, tab_est, tab_hall = st.tabs(
    ["🔎 Exploración de datos", "📊 Visualizaciones", "🧪 Validación estadística", "💡 Hallazgos"]
)

# ---------------------------------------------------------------------------
# 1. Exploración de datos
# ---------------------------------------------------------------------------
with tab_exp:
    cap = df_f["Capacidad (MW)"]
    pct_ren = df_f.loc[df_f["Categoría"] == "Renovable", "Capacidad (MW)"].sum() / cap.sum() * 100

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Plantas", num(len(df_f)), help="Número de plantas que cumplen los filtros.", border=True)
    c2.metric("Tamaño promedio", f"{num(cap.mean(), 1)} MW",
              help="Media de la capacidad. Se infla por unas pocas plantas gigantes.", border=True)
    c3.metric("Desviación estándar", f"{num(cap.std(), 1)} MW" if len(cap) > 1 else "—",
              help="Qué tan distintos son los tamaños entre sí. Si supera al promedio, "
                   "hay plantas muy pequeñas junto a plantas enormes.", border=True)
    c4.metric("Tamaño típico (mediana)", f"{num(cap.median(), 1)} MW",
              help="La mitad de las plantas es más pequeña que este valor. "
                   "Representa mejor a la planta 'típica' que el promedio.", border=True)
    c5.metric("Capacidad total", f"{num(cap.sum() / 1000, 1)} GW",
              delta=f"{num(pct_ren, 1)} % renovable", delta_color="off",
              help="1 GW = 1.000 MW.", border=True)

    st.subheader("Tabla de plantas")
    st.caption("Ordene haciendo clic en el encabezado de cada columna. Use la lupa para buscar una planta.")
    st.dataframe(
        df_f.drop(columns=["lat", "lon"]).sort_values("Capacidad (MW)", ascending=False),
        hide_index=True,
        height=420,
        column_config={
            "Capacidad (MW)": st.column_config.NumberColumn(format="%.1f"),
            "Año de inicio": st.column_config.NumberColumn(format="%d"),
            "Generación estimada (GWh/año)": st.column_config.NumberColumn(format="%.0f"),
        },
    )
    st.download_button(
        "⬇️ Descargar datos filtrados (CSV)",
        df_f.drop(columns=["lat", "lon"]).to_csv(index=False).encode("utf-8"),
        file_name="plantas_filtradas.csv",
        mime="text/csv",
    )

    with st.expander("🗺️ Ver en el mapa las plantas grandes (500 MW o más) de la selección"):
        mapa = df_f[df_f["Capacidad (MW)"] >= 500].dropna(subset=["lat", "lon"]).copy()
        if mapa.empty:
            st.info("La selección no tiene plantas de 500 MW o más con ubicación registrada.")
        else:
            mapa["color"] = mapa["Categoría"].map(COLORES)
            mapa["tamaño"] = np.sqrt(mapa["Capacidad (MW)"]) * 600
            st.map(mapa, latitude="lat", longitude="lon", color="color", size="tamaño")
            st.caption("Verde: renovable · Marrón: fósil · Morado: nuclear. "
                       "El tamaño del círculo crece con la capacidad.")

# ---------------------------------------------------------------------------
# 2. Visualizaciones (gráficos de la Tarea 3, Parte 3, ahora filtrables)
# ---------------------------------------------------------------------------
with tab_vis:
    cats_presentes = [c for c in ORDEN if c in df_f["Categoría"].unique()]

    col_a, col_b = st.columns(2)

    # Gráfico 1 (T3): número de plantas por combustible
    with col_a:
        st.markdown("##### ¿Qué fuentes tienen más plantas?")
        conteo = (df_f.groupby(["Combustible", "Categoría"]).size()
                  .reset_index(name="Plantas").sort_values("Plantas", ascending=False))
        fig, ax = plt.subplots(figsize=(7, max(3, 0.45 * len(conteo) + 1)))
        sns.barplot(data=conteo, y="Combustible", x="Plantas", hue="Categoría",
                    palette=COLORES, dodge=False, ax=ax)
        for cont in ax.containers:
            ax.bar_label(cont, labels=[formato_miles(v) for v in cont.datavalues],
                         padding=3, fontsize=9)
        ax.set(xlabel="Número de plantas", ylabel="")
        ax.xaxis.set_major_formatter(FuncFormatter(formato_miles))
        ax.legend(title="Tipo de energía", loc="lower right")
        st.pyplot(fig)
        plt.close(fig)
        st.caption("Cuenta plantas, **no** cuánta energía aportan: muchas plantas solares "
                   "pequeñas pueden sumar menos que una sola central grande.")

    # Gráfico 3 (T3): participación en la capacidad instalada
    with col_b:
        st.markdown("##### ¿Qué parte de la capacidad aporta cada tipo de energía?")
        cap_cat = df_f.groupby("Categoría")["Capacidad (MW)"].sum().reindex(cats_presentes)
        fig, ax = plt.subplots(figsize=(7, 5.4))
        part = cap_cat / cap_cat.sum() * 100
        # Se ocultan etiquetas de porciones < 3 % para que no se superpongan (van en la leyenda)
        ax.pie(cap_cat, labels=[f"{c}\n{num(v / 1000)} GW" if pc >= 3 else ""
                                for (c, v), pc in zip(cap_cat.items(), part)],
               colors=[COLORES[c] for c in cap_cat.index],
               autopct=lambda pc: f"{num(pc, 1)} %" if pc >= 3 else "",
               startangle=90, pctdistance=0.75, wedgeprops={"edgecolor": "white"},
               textprops={"fontsize": 10})
        ax.axis("equal")
        ax.legend([f"{c}: {num(pc, 1)} %" for c, pc in part.items()], loc="upper center",
                  bbox_to_anchor=(0.5, -0.02), ncol=len(part), fontsize=9, frameon=False)
        st.pyplot(fig)
        plt.close(fig)
        st.caption("Porcentaje de la capacidad total (la potencia que pueden entregar las plantas).")

    col_c, col_d = st.columns(2)

    # Gráfico 2 (T3): boxplot de capacidad por categoría
    with col_c:
        st.markdown("##### ¿Qué tan grandes son las plantas de cada tipo?")
        fig, ax = plt.subplots(figsize=(7, 5))
        sns.boxplot(data=df_f, x="Categoría", y="Capacidad (MW)", order=cats_presentes,
                    hue="Categoría", palette=COLORES, legend=False,
                    flierprops={"marker": ".", "alpha": 0.3}, ax=ax)
        ax.set_yscale("log")
        ax.yaxis.set_major_formatter(FuncFormatter(formato_miles))
        ax.set(xlabel="", ylabel="Tamaño de la planta (MW, escala que crece ×10)")
        st.pyplot(fig)
        plt.close(fig)
        st.caption("La línea dentro de cada caja es el tamaño típico. Cada salto del eje "
                   "multiplica por 10. Los puntos sueltos son plantas excepcionalmente grandes.")

    # Gráfico 8 (T3): países con mayor capacidad por categoría
    with col_d:
        st.markdown("##### ¿Cómo producen electricidad los países con más capacidad?")
        top = df_f.groupby("País")["Capacidad (MW)"].sum().nlargest(8).index
        pais_cat = (df_f[df_f["País"].isin(top)]
                    .groupby(["País", "Categoría"])["Capacidad (MW)"].sum().div(1000)
                    .reset_index(name="GW"))
        fig, ax = plt.subplots(figsize=(7, 5))
        sns.barplot(data=pais_cat, y="País", x="GW", hue="Categoría", order=top,
                    hue_order=cats_presentes, palette=COLORES, ax=ax)
        ax.set(xlabel="Capacidad instalada (GW)", ylabel="")
        ax.legend(title="Tipo de energía", loc="lower right")
        st.pyplot(fig)
        plt.close(fig)
        st.caption("Hasta 8 países con mayor capacidad dentro de la selección.")

    # Gráfico 7 (T3): tendencia temporal
    st.markdown("##### ¿Las plantas nuevas son más renovables que las antiguas?")
    con_anio = df_f.dropna(subset=["Año de inicio"])
    con_anio = con_anio[con_anio["Año de inicio"].between(max(anios[0], 1970), min(anios[1], 2017))]
    if con_anio["Año de inicio"].nunique() < 3:
        st.info("No hay suficientes años en la selección para mostrar una tendencia. "
                "Amplíe el rango de años o los tipos de energía.")
    else:
        anual = (con_anio.groupby(["Año de inicio", "Categoría"])["Capacidad (MW)"].sum()
                 .unstack(fill_value=0).div(1000))
        anual = anual[[c for c in ORDEN if c in anual.columns]]
        fig, ax1 = plt.subplots(figsize=(13, 4.6))
        anual.plot(kind="bar", stacked=True, color=[COLORES[c] for c in anual.columns],
                   width=0.85, ax=ax1, alpha=0.85)
        ax1.set(xlabel="Año en que la planta empezó a operar",
                ylabel="Capacidad nueva (GW)")
        etiquetas = [str(a) if a % 5 == 0 else "" for a in anual.index]
        ax1.set_xticklabels(etiquetas, rotation=0)
        ax1.legend(title="Tipo de energía", loc="upper left")
        if "Renovable" in anual.columns and len(anual.columns) > 1:
            ax2 = ax1.twinx()
            pct = anual["Renovable"] / anual.sum(axis=1) * 100
            ax2.plot(range(len(pct)), pct.values, color="black", lw=2, marker="o", ms=3,
                     label="% renovable de lo nuevo")
            ax2.set_ylim(0, 100)
            ax2.set_ylabel("% de la capacidad nueva que es renovable")
            ax2.grid(False)
            ax2.legend(loc="upper center")
        st.pyplot(fig)
        plt.close(fig)
        st.caption("Barras: capacidad que entró en operación cada año. Línea negra: qué porcentaje "
                   "de esa capacidad nueva fue renovable. Solo incluye plantas con año registrado; "
                   "los últimos años del registro están incompletos.")

    # Gráfico 4 (T3): capacidad vs generación estimada
    with st.expander("➕ Ver relación entre tamaño de la planta y energía que produce"):
        gen = df_f.dropna(subset=["Generación estimada (GWh/año)"])
        if len(gen) < 3:
            st.info("No hay suficientes plantas con generación estimada en la selección.")
        else:
            fig, ax = plt.subplots(figsize=(11, 5.5))
            sns.scatterplot(data=gen, x="Capacidad (MW)", y="Generación estimada (GWh/año)",
                            hue="Categoría", hue_order=cats_presentes, palette=COLORES,
                            alpha=0.4, s=12, edgecolor=None, ax=ax)
            ax.set_xscale("log")
            ax.set_yscale("symlog", linthresh=1)
            ax.xaxis.set_major_formatter(FuncFormatter(formato_miles))
            ax.yaxis.set_major_formatter(FuncFormatter(formato_miles))
            ax.set(xlabel="Tamaño de la planta (MW)",
                   ylabel="Electricidad estimada al año (GWh)")
            ax.legend(title="Tipo de energía", markerscale=2)
            st.pyplot(fig)
            plt.close(fig)
            st.caption("Las plantas más grandes producen más electricidad. Las nucleares quedan "
                       "arriba porque funcionan casi todo el tiempo; solares y eólicas, más abajo, "
                       "porque dependen del sol y del viento. Ojo: la generación de este dataset es "
                       "una estimación calculada a partir del tamaño, por eso los puntos forman líneas.")

# ---------------------------------------------------------------------------
# 3. Validación estadística (Tarea 3, Parte 1)
# ---------------------------------------------------------------------------
with tab_est:
    st.subheader("¿Las plantas fósiles son realmente más grandes que las renovables?")
    st.markdown(
        "En los datos se ve que las plantas fósiles son, en promedio, más grandes. "
        "Pero, ¿esa diferencia es **real** o podría ser **casualidad**? Para comprobarlo se "
        "aplicó una prueba estadística que compara el tamaño promedio de los dos grupos."
    )

    fosil = df_f.loc[df_f["Categoría"] == "Fósil", "Capacidad (MW)"]
    renov = df_f.loc[df_f["Categoría"] == "Renovable", "Capacidad (MW)"]

    if len(fosil) < 2 or len(renov) < 2:
        st.info("Para esta comprobación la selección debe incluir al menos 2 plantas fósiles "
                "y 2 renovables. Ajuste el filtro **Tipo de energía**.")
    else:
        t_stat, p_valor = prueba_t(fosil, renov)
        veces = fosil.mean() / renov.mean()
        significativa = p_valor < 0.05

        m1, m2, m3 = st.columns(3)
        m1.metric("Planta fósil promedio", f"{num(fosil.mean())} MW", border=True)
        m2.metric("Planta renovable promedio", f"{num(renov.mean())} MW", border=True)
        m3.metric("Diferencia", f"{num(veces, 1)} veces" if veces >= 1 else f"{num(1 / veces, 1)} veces menor",
                  border=True)

        if significativa and veces > 1:
            st.success(
                f"**Resultado: la diferencia es real, no es casualidad.** En la selección actual, "
                f"una planta fósil es en promedio unas **{num(veces, 1)} veces más grande** que una "
                f"renovable. Si los dos tipos de planta tuvieran en realidad el mismo tamaño, sería "
                f"prácticamente imposible encontrar una diferencia así en {num(len(fosil) + len(renov))} plantas."
            )
        elif significativa:
            st.success(
                f"**Resultado: la diferencia es real**, pero en esta selección las renovables son "
                f"en promedio más grandes que las fósiles (por ejemplo, por grandes represas)."
            )
        else:
            st.warning(
                "**Resultado: con estos filtros no se puede afirmar que haya diferencia.** "
                "La distancia entre los promedios podría deberse al azar (por ejemplo, porque "
                "quedan muy pocas plantas en la selección)."
            )

        st.markdown(
            "**¿Qué significa en la práctica?** Para reunir la misma capacidad que una central "
            "fósil típica se necesitan varias plantas renovables. Por eso las renovables ganan en "
            "**número de plantas**, pero todavía no en **capacidad total**. "
            "Esto no dice que una fuente sea mejor que otra: solo describe su tamaño."
        )

        with st.expander("🔬 Detalle técnico (para analistas)"):
            st.markdown(
                f"- Prueba t de Welch para dos muestras independientes con varianzas distintas "
                f"(`scipy.stats.ttest_ind`, `equal_var=False`), igual que en la Tarea 3, Parte 1.\n"
                f"- H0: μ_fósil = μ_renovable · H1: μ_fósil ≠ μ_renovable · α = 0,05\n"
                f"- n fósil = {num(len(fosil))}, n renovable = {num(len(renov))}\n"
                f"- t = {t_stat:.3f}, p-value = {p_valor:.2e} → "
                f"**{'se rechaza' if significativa else 'no se rechaza'} H0**\n"
                f"- Con datos completos: t ≈ 45,5 y p < 0,001. La conclusión se mantiene con "
                f"log(1 + MW), así que no depende solo de las plantas gigantes.\n"
                f"- Advertencia: con miles de plantas casi cualquier diferencia resulta "
                f"significativa; aquí además la diferencia es grande en magnitud."
            )

    st.divider()
    st.subheader("¿Cambió el tipo de planta que se construye desde el año 2000?")
    con_anio = df_f.dropna(subset=["Año de inicio"]).copy()
    con_anio["Periodo"] = np.where(con_anio["Año de inicio"] < 2000, "Antes de 2000", "Desde 2000")
    tabla = pd.crosstab(con_anio["Categoría"], con_anio["Periodo"])
    if tabla.shape[0] < 2 or tabla.shape[1] < 2:
        st.info("Esta comprobación necesita al menos dos tipos de energía y plantas de ambos "
                "periodos (antes y después de 2000). Amplíe los filtros.")
    else:
        chi2, p_chi, gl = prueba_chi2(tabla)
        pct = (tabla / tabla.sum() * 100).round(1).reindex([c for c in ORDEN if c in tabla.index])
        texto_ren = ""
        if "Renovable" in pct.index:
            texto_ren = (f" Las renovables pasan de ser el **{num(pct.loc['Renovable', 'Antes de 2000'], 1)} %** "
                         f"de las plantas construidas antes de 2000 al "
                         f"**{num(pct.loc['Renovable', 'Desde 2000'], 1)} %** de las construidas desde 2000.")
        if p_chi < 0.05:
            st.success("**Resultado: sí cambió.** La mezcla de tipos de planta construidas antes y "
                       "después del año 2000 es distinta, y esa diferencia no se explica por azar." + texto_ren)
        else:
            st.warning("**Resultado: con estos filtros no se observa un cambio claro** entre los dos periodos."
                       + texto_ren)
        st.dataframe(pct.rename_axis("Tipo de energía").map(lambda v: f"{num(v, 1)} %"))
        with st.expander("🔬 Detalle técnico (para analistas)"):
            st.markdown(
                f"- Prueba chi-cuadrado de independencia (`scipy.stats.chi2_contingency`).\n"
                f"- H0: tipo de energía y periodo son independientes · α = 0,05\n"
                f"- χ² = {num(chi2, 2)}, grados de libertad = {gl}, p-value = {p_chi:.2e}\n"
                f"- Solo incluye plantas con año registrado ({num(len(con_anio))} en la selección)."
            )

# ---------------------------------------------------------------------------
# 4. Hallazgos: narrativa para audiencia no técnica (datos completos, sin filtros)
# ---------------------------------------------------------------------------
with tab_hall:
    st.info("Esta sección resume el análisis con **todos los datos** (no cambia con los filtros).")

    st.header("¿Qué analicé?")
    st.markdown(
        "Revisé una base de datos pública del World Resources Institute con casi **29.000 plantas "
        "que producen electricidad en 164 países**: represas, parques solares y eólicos, centrales "
        "de carbón, gas y petróleo, y centrales nucleares. De cada planta se conoce su ubicación, "
        "la fuente que usa, su tamaño (la potencia máxima que puede entregar, medida en megavatios) "
        "y, en la mitad de los casos, el año en que empezó a funcionar. La pregunta era sencilla: "
        "**¿el mundo produce su electricidad con fuentes limpias o con combustibles fósiles, y está "
        "cambiando eso?**"
    )

    st.header("¿Qué encontré?")
    total = datos["Capacidad (MW)"].sum()
    resumen = pd.DataFrame({
        "De cada 100 plantas": datos["Categoría"].value_counts(normalize=True) * 100,
        "De cada 100 MW de capacidad": datos.groupby("Categoría")["Capacidad (MW)"].sum() / total * 100,
    }).reindex(ORDEN)

    g1, g2 = st.columns(2)
    with g1:
        fig, ax = plt.subplots(figsize=(7, 4.3))
        resumen.T.plot(kind="barh", stacked=True, color=[COLORES[c] for c in ORDEN],
                       ax=ax, width=0.6, edgecolor="white")
        for cont, cat in zip(ax.containers, ORDEN):
            ax.bar_label(cont, labels=[f"{v:.0f}" if v >= 5 else "" for v in cont.datavalues],
                         label_type="center", color="white", fontsize=12, fontweight="bold")
        ax.set(xlim=(0, 100), xlabel="Porcentaje", ylabel="")
        ax.invert_yaxis()
        ax.legend(title="", ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.18), frameon=False)
        ax.set_title("Hay muchas más plantas renovables,\npero la mayor parte de la capacidad sigue siendo fósil",
                     fontsize=12)
        st.pyplot(fig)
        plt.close(fig)

    with g2:
        nuevas = datos.dropna(subset=["Año de inicio"])
        nuevas = nuevas[nuevas["Año de inicio"].between(1990, 2017)]
        anual = nuevas.groupby("Año de inicio")["Capacidad (MW)"].sum()
        anual_ren = nuevas[nuevas["Categoría"] == "Renovable"].groupby("Año de inicio")["Capacidad (MW)"].sum()
        pct_ren_anual = (anual_ren / anual * 100).reindex(anual.index, fill_value=0)
        fig, ax = plt.subplots(figsize=(7, 4.3))
        ax.fill_between(pct_ren_anual.index.astype(int), pct_ren_anual.values,
                        color=COLORES["Renovable"], alpha=0.25)
        ax.plot(pct_ren_anual.index.astype(int), pct_ren_anual.values,
                color=COLORES["Renovable"], lw=2.5, marker="o", ms=4)
        ax.set(ylim=(0, 100), xlabel="Año en que la planta empezó a operar",
               ylabel="% de la capacidad nueva que es renovable")
        ax.set_title("Desde 2006 crece la parte renovable\nde la capacidad que se construye cada año", fontsize=12)
        st.pyplot(fig)
        plt.close(fig)
        st.caption("Los dos últimos años tienen pocos datos registrados: tómelos con cautela.")

    st.markdown(
        "1. **Dos de cada tres plantas son renovables, pero solo una cuarta parte de la capacidad "
        "lo es.** Los combustibles fósiles siguen aportando cerca de **dos tercios** de la "
        "capacidad mundial registrada.\n"
        "2. **Las plantas renovables son mucho más pequeñas.** Una central fósil es, en promedio, "
        "unas **6 veces más grande** que una planta renovable. Comprobamos que esta diferencia es "
        "real y no producto del azar.\n"
        "3. **Lo nuevo es cada vez más limpio.** Entre las plantas construidas antes del año 2000, "
        "apenas 2 de cada 100 eran solares o eólicas; entre las construidas desde 2000 son casi "
        "**45 de cada 100**.\n"
        "4. **Pocas plantas concentran casi toda la capacidad.** El 16 % de las plantas (las más "
        "grandes) reúne el **85 %** de la capacidad, y **China y Estados Unidos** suman casi la "
        "mitad del total.\n"
        "5. **Tamaño y producción van de la mano, pero con matices.** Las plantas más grandes "
        "aparecen casi siempre con mayor producción estimada de electricidad. Ojo: en esta base de "
        "datos la producción se *estimó* a partir del tamaño, así que parte de esa coincidencia es "
        "automática. Además, el tamaño no garantiza la producción: una planta solar o eólica "
        "entrega menos electricidad que una central de igual tamaño, porque el sol y el viento no "
        "están disponibles todo el día. **Al comparar proyectos, conviene pedir cuánta electricidad "
        "producirán al año, no solo su tamaño.**"
    )

    st.header("¿Qué significa?")
    st.markdown(
        "- La transición energética **ya empezó, pero va a mitad de camino**: contar plantas da "
        "una imagen demasiado optimista; lo que importa es la capacidad.\n"
        "- Como las renovables son pequeñas, **reemplazar una sola central de carbón exige muchos "
        "proyectos renovables** y, con ellos, más permisos, más terrenos y más líneas de transmisión.\n"
        "- Como pocas centrales grandes concentran la mayor parte de la capacidad, **las decisiones "
        "sobre unas cuantas plantas (y unos pocos países) mueven el total mundial**.\n"
        "- Tener una planta grande no garantiza producir mucho: **importa cuántas horas al año "
        "puede funcionar**."
    )

    st.header("¿Qué se recomendaría?")
    st.markdown(
        "1. **Medir el avance por capacidad y por energía producida, no por número de proyectos.** "
        "Un informe que diga \"inauguramos 50 parques solares\" debe acompañarse de cuántos MW "
        "suman y cuánta electricidad entregan.\n"
        "2. **Priorizar el reemplazo de las grandes centrales fósiles** (el 16 % de plantas que "
        "concentra el 85 % de la capacidad): ahí está el mayor efecto por cada decisión.\n"
        "3. **Planear la red eléctrica para muchos proyectos pequeños y dispersos**, e invertir en "
        "almacenamiento para cubrir las horas sin sol ni viento.\n"
        "4. **Mejorar los datos antes de tomar decisiones finas:** a casi la mitad de las plantas le "
        "falta el año de inicio y la producción real solo se conoce bien en Estados Unidos. Por eso "
        "el avance de las renovables probablemente está **subestimado**."
    )

    with st.expander("ℹ️ Acerca del análisis y sus límites"):
        st.markdown(
            "- **Fuente:** Global Power Plant Database v1.2.0 (World Resources Institute, 2019). "
            "Los datos llegan aproximadamente hasta 2017–2018.\n"
            "- **Capacidad ≠ energía producida:** la capacidad es la potencia máxima; la energía "
            "real depende de cuántas horas funciona la planta.\n"
            "- **Relación no es causa:** que dos cosas aparezcan juntas en los datos no prueba que "
            "una provoque la otra.\n"
            "- Se corrigieron 17 plantas con coordenadas imposibles y se excluyeron 3 sin combustible.\n"
            "- El análisis técnico completo está en el notebook de la Tarea 3."
        )

st.divider()
st.caption(
    "Elaborado por **Renan Fabio Jimenez Jimenez** · Programación para el análisis de datos "
    "(203238834), Grupo 3 · Universidad Nacional Abierta y a Distancia (UNAD) · Noviembre de 2026"
)
