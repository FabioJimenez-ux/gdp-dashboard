# Output de Claude (Anthropic) al PROMPT VAGO del Ejercicio T4-A:
# "Hazme un dashboard en Streamlit de mi EDA del Global Power Plant Database."
# Se guarda sin modificar para documentar la comparación.

import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Global Power Plant Dashboard", layout="wide")
st.title("🌍 Global Power Plant Database - EDA Dashboard")

@st.cache_data
def load_data():
    df = pd.read_csv("global_power_plant_database.csv")
    return df

df = load_data()

# Sidebar filters
st.sidebar.header("Filters")
countries = st.sidebar.multiselect("Country", sorted(df["country_long"].unique()))
fuels = st.sidebar.multiselect("Primary fuel", sorted(df["primary_fuel"].unique()))

filtered = df.copy()
if countries:
    filtered = filtered[filtered["country_long"].isin(countries)]
if fuels:
    filtered = filtered[filtered["primary_fuel"].isin(fuels)]

# KPIs
col1, col2, col3 = st.columns(3)
col1.metric("Power plants", len(filtered))
col2.metric("Total capacity (MW)", f"{filtered['capacity_mw'].sum():,.0f}")
col3.metric("Countries", filtered["country_long"].nunique())

# Charts
st.subheader("Capacity by primary fuel")
fig1 = px.bar(filtered.groupby("primary_fuel")["capacity_mw"].sum().reset_index(),
              x="primary_fuel", y="capacity_mw")
st.plotly_chart(fig1, use_container_width=True)

st.subheader("Plants map")
fig2 = px.scatter_geo(filtered, lat="latitude", lon="longitude", color="primary_fuel",
                      size="capacity_mw", hover_name="name")
st.plotly_chart(fig2, use_container_width=True)

st.subheader("Commissioning year distribution")
fig3 = px.histogram(filtered, x="commissioning_year", nbins=50)
st.plotly_chart(fig3, use_container_width=True)

st.subheader("Data")
st.dataframe(filtered)
