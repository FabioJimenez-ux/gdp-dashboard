# ⚡ ¿Con qué produce electricidad el mundo? — Dashboard interactivo

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)]([https://REEMPLAZAR-CON-TU-URL.streamlit.app](https://gdp-dashboard-ggghctnnyybwjjfskgbvdf.streamlit.app/))

**🔗 Dashboard publicado:** [(https://gdp-dashboard-ggghctnnyybwjjfskgbvdf.streamlit.app/](https://gdp-dashboard-ggghctnnyybwjjfskgbvdf.streamlit.app/)

## Descripción del proyecto

Este dashboard comunica, a una audiencia no técnica, los resultados del Análisis Exploratorio de Datos (EDA) realizado en la Tarea 3 del curso *Programación para el análisis de datos* (UNAD). El análisis responde una pregunta central de la transición energética: **¿cómo se reparte la capacidad de generación eléctrica del mundo entre fuentes renovables y fósiles, y está cambiando esa proporción en las plantas construidas en las últimas décadas?**

Se usó el **Global Power Plant Database v1.2.0** del World Resources Institute, que reúne **28.661 plantas de generación eléctrica en 164 países**, con su combustible principal, su capacidad instalada en megavatios (MW), su ubicación y, en la mitad de los casos, su año de puesta en marcha. Se eligió porque tiene cobertura mundial, proviene de fuentes oficiales y permite comparar países, tecnologías y épocas.

El dashboard no es un análisis nuevo: presenta los mismos datos y conclusiones de la Tarea 3 de forma interactiva. Permite filtrar por tipo de energía, fuente, país, tamaño de la planta y año; muestra métricas y una tabla filtrable; reproduce los gráficos principales del EDA; explica en lenguaje claro las pruebas estadísticas (prueba t de Welch y chi-cuadrado), y cierra con una narrativa de hallazgos y recomendaciones para tomadores de decisiones.

## Capturas de pantalla

**Exploración de datos (filtros, métricas y tabla)**
![Exploración de datos](assets/01_exploracion.png)

**Visualizaciones filtradas (ejemplo: Brasil y Colombia, solo renovable y fósil)**
![Visualizaciones con filtros](assets/05_filtros_brasil_colombia.png)

**Validación estadística en lenguaje claro**
![Validación estadística](assets/03_validacion.png)

**Hallazgos para audiencia no técnica**
![Hallazgos](assets/04_hallazgos_completo.png)

## Hallazgos principales

1. **Dos de cada tres plantas son renovables, pero solo el 26 % de la capacidad lo es.** Los combustibles fósiles aportan el 66 % de la capacidad registrada y la nuclear el 7,7 %.
2. **Las plantas fósiles son, en promedio, unas 6 veces más grandes** que las renovables (430 MW frente a 73 MW); la prueba t de Welch confirma que la diferencia no es casual (p < 0,001).
3. **Lo nuevo es más limpio:** las plantas solares y eólicas pasan del 1,7 % de las construidas antes de 2000 al 45 % de las construidas desde 2000 (la prueba chi-cuadrado confirma el cambio de composición).
4. **La capacidad está muy concentrada:** el 16 % de las plantas reúne el 85 % de la capacidad, y China y Estados Unidos suman cerca del 45 % del total.
5. **Tamaño y producción estimada van de la mano (r = 0,91)**, pero la producción del dataset se estimó a partir del tamaño, así que esa relación no prueba causalidad y no reemplaza conocer la producción real.

## Estructura del repositorio

```
├── app.py                              # Código principal del dashboard
├── global_power_plant_database.csv     # Dataset (7,3 MB)
├── requirements.txt                    # Librerías necesarias
├── README.md
├── .streamlit/config.toml              # Tema visual
├── assets/                             # Capturas de pantalla
└── ia/                                 # Evidencias de los ejercicios de IA (T4-A y T4-B)
```

## Instalación y ejecución local

1. Instale **Python 3.10 o superior** y **Git**.
2. Clone el repositorio y entre a la carpeta:
   ```bash
   git clone https://github.com/REEMPLAZAR-USUARIO/dashboard-energia-mundial.git
   cd dashboard-energia-mundial
   ```
3. (Opcional, recomendado) Cree y active un entorno virtual:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS / Linux:
   source .venv/bin/activate
   ```
4. Instale las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
5. Ejecute el dashboard:
   ```bash
   streamlit run app.py
   ```
6. Abra en el navegador **http://localhost:8501** (normalmente se abre solo).

**Fuente de los datos:** Byers, L., et al. (2019). *A global database of power plants* (v1.2.0). World Resources Institute. https://datasets.wri.org/dataset/globalpowerplantdatabase

## Autor

- **Estudiante de Maestria:** Renan Fabio Jimenez Jimenez
- **Curso:** Programación para el análisis de datos (203238834) — Grupo 203238834_3
- **Tutor:** Felipe Alexander Pipicano Guzman
- **Universidad:** Universidad Nacional Abierta y a Distancia (UNAD)
- **Fecha:** noviembre de 2026
