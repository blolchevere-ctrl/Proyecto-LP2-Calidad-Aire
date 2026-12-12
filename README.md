# Brechas de monitoreo de la calidad del aire en el Perú

**Proyecto integrador grupal · Lenguaje de Programación II · UNALM · 2026-II**

---

## 1. Título y resumen ejecutivo

Este proyecto identifica **dónde el Perú no cuenta con vigilancia de la calidad del aire cercana**. Integra, mediante servicios web **ArcGIS REST**, dos fuentes oficiales: las **estaciones de monitoreo del OEFA** (plataforma PIFA) y la **capa de centros poblados del IGN/IDEP**.

Con el cruce espacial se calcula, con la fórmula de **Haversine**, la distancia mínima (km) desde cada capital departamental hasta la estación OEFA más cercana. Los departamentos con distancia **mayor a 50 km** se clasifican como **brecha crítica**.

**Decisión que apoya:** priorizar en qué departamentos conviene reforzar o ampliar la red de monitoreo, con tablas resumen, tres gráficos analíticos y un mapa interactivo.

> **Alcance:** la brecha mide distancia a estaciones de la red OEFA en las capas consultadas. No mide niveles de contaminación ni considera otras redes (por ejemplo, SENAMHI).

**Flujo general**

```text
ArcGIS REST (OEFA, IGN/IDEP) → extractor.py → procesador.py → visualizador.py → mapa_interactivo.py
        JSON, outSR=4326          datos crudos    CSV procesados    figuras (docs/)    mapa interactivo
```

---

## 2. Equipo y roles

| Integrante | Rol                                                                                         | Módulos / entregables                          |
| ---------- | ------------------------------------------------------------------------------------------- | ---------------------------------------------- |
| **Brian**  | Arquitectura modular, extracción de APIs ArcGIS REST y cruce espacial (distancia Haversine) | `src/extractor.py`, `src/procesador.py`        |
| **Abel**   | Notebook principal y visualizaciones                                                        | `main.ipynb`, `src/visualizador.py`            |
| **Ángel**  | Mapa interactivo de brechas                                                                 | `src/mapa_interactivo.py`                      |
| **César**  | Documentación técnica (`README.md`), bitácora de prompts y sustentación                     | `README.md`, bitácora de IA, presentación oral |

---

## 3. Estructura del repositorio

```text
proyecto-integrador-lp2/
├── src/
│   ├── extractor.py          # Consumo ArcGIS REST (OEFA e IGN/IDEP), WGS84, metadatos de fuente y fecha
│   ├── procesador.py         # Limpieza territorial, regex/unicodedata, UBIGEO y distancia Haversine
│   ├── visualizador.py       # Tres gráficos de alta resolución (300 DPI)
│   └── mapa_interactivo.py   # Mapa interactivo de brechas
├── data/                     # Datos descargados y tablas procesadas (CSV)
├── docs/                     # Figuras generadas y documentación
├── main.ipynb                # Notebook principal con el flujo completo
├── requirements.txt          # Dependencias del proyecto
└── README.md                 # Este documento
```

---

## 4. Fuentes de datos oficiales

| Fuente          | Servicio                                                                                                                | Campos utilizados                         |
| --------------- | ----------------------------------------------------------------------------------------------------------------------- | ----------------------------------------- |
| **OEFA · PIFA** | ArcGIS REST publicado en el catálogo PIFA: <https://pifa.oefa.gob.pe/catalogo/detail/cat-48>                            | `UBIGEO`, `DEPARTAMENTO`, `NOMB_ESTACION` |
| **IGN / IDEP**  | ArcGIS REST: <https://www.idep.gob.pe/geoportal/rest/services/DATOS_GEOESPACIALES/CENTROS_POBLADOS_DISPERSOS/MapServer> | `CODIGO`, `CAT_POBLAD`, `DEP`             |

> La URL del endpoint de consulta (`/query`) de cada servicio está definida en `src/extractor.py`, que es la referencia única de las direcciones usadas en la descarga.

**Detalles técnicos**

| Aspecto                        | Definición                                                                                 |
| ------------------------------ | ------------------------------------------------------------------------------------------ |
| Formato de respuesta           | JSON                                                                                       |
| Sistema de referencia          | **WGS84 (EPSG:4326)**, forzado con `outSR=4326`; coordenadas decimales (longitud, latitud) |
| Trazabilidad                   | Cada consulta registra la fuente y la fecha de consulta                                    |
| Validación de coordenadas      | Se comprueba que caigan dentro del territorio peruano                                      |
| Normalización de nombres       | Departamentos sin tildes (`re` / `unicodedata`)                                            |
| Identificador territorial      | UBIGEO distrital de 6 dígitos, extraído con expresión regular                              |
| Distancia                      | Haversine vectorizado (`numpy`), en km, línea recta sobre la esfera                        |
| **Criterio de brecha crítica** | **Distancia mínima a una estación OEFA > 50 km**                                           |

**Fórmula de Haversine** (R = 6371 km; φ = latitud, λ = longitud en radianes):

```text
a = sin²(Δφ/2) + cos(φ1) · cos(φ2) · sin²(Δλ/2)
d = 2 · R · arcsin(√a)
```

La distancia de cada capital departamental se calcula contra todas las estaciones y se conserva el mínimo.

---

## 5. Guía de instalación y ejecución

**Clonar el proyecto e instalar dependencias**

```bash
git clone https://github.com/<usuario>/proyecto-integrador-lp2.git
cd proyecto-integrador-lp2
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**Ejecutar los scripts en orden**

```bash
python src/extractor.py          # 1. Descarga las fuentes y registra metadatos (fuente, fecha)
python src/procesador.py         # 2. Limpieza territorial, UBIGEO y distancia Haversine
python src/visualizador.py       # 3. Genera las tres figuras en docs/
python src/mapa_interactivo.py   # 4. Genera el mapa interactivo
```

El orden importa: cada script usa los archivos que produce el anterior. Como alternativa, abrir `main.ipynb` y ejecutar todas las celdas.

---

## 6. Resultados visuales

### Figura 1. Ranking de brecha departamental (umbral crítico de 50 km)

![Brecha](docs/fig1_brecha_departamental.png)

### Figura 2. Estaciones vs. distancia (dispersión)

![Dispersión estaciones vs distancia](docs/fig2_dispersion_estaciones_distancia.png)

### Figura 3. Niveles de cobertura

![Niveles de cobertura](docs/fig3_niveles_cobertura.png)

### Mapa interactivo

![Mapa interactivo de brechas](docs/mapa_interactivo.png)

> Las figuras se generan al ejecutar `src/visualizador.py` y se guardan en `docs/`; la captura del mapa corresponde al archivo producido por `src/mapa_interactivo.py`.

**Hallazgos principales** (tabla resumen departamental del equipo):

- **11 departamentos** no registran estaciones históricas.
- Mayores brechas: **Loreto (532.76 km)**, **Madre de Dios (342.81 km)** y **San Martín (308.11 km)**.

---

## 7. Bitácora de prompts (uso de IA generativa)

La IA generativa se utilizó como **asistente técnico**. El equipo revisó, ejecutó y validó todo el código y asume la responsabilidad del producto final.

### Bitácora de prompts utilizados en el desarrollo

1. **Diseño de arquitectura y conexión a APIs ArcGIS REST (`src/extractor.py`):**
   - _Prompt:_ "Actúa como desarrollador senior en Python. Crea una clase modular llamada ExtractorArcGIS que consuma servicios REST de OEFA e IGN/IDEP en formato JSON, forzando la proyección espacial WGS84 (outSR=4326) para obtener coordenadas decimales (longitud y latitud) y registrando metadatos de fuente y fecha de consulta."
   - _Validación aplicada:_ Se verificaron los campos reales devueltos por ambos endpoints (UBIGEO, DEPARTAMENTO, NOMB_ESTACION en OEFA; CODIGO, CAT_POBLAD, DEP en IDEP) y se comprobó que las coordenadas cayeran dentro del territorio peruano.

2. **Limpieza territorial y cálculo vectorial Haversine (`src/procesador.py`):**
   - _Prompt:_ "Implementa una clase ProcesadorCalidadAire en Python usando pandas, numpy y expresiones regulares (re/unicodedata) para normalizar nombres de departamentos sin tildes, extraer el UBIGEO distrital de 6 dígitos y calcular de forma vectorial la distancia mínima Haversine en kilómetros desde cada capital departamental hacia la estación OEFA más cercana."
   - _Validación aplicada:_ Se contrastó la tabla resumen departamental generada, confirmando 11 departamentos con 0 estaciones históricas y las mayores brechas en Loreto (532.76 km), Madre de Dios (342.81 km) y San Martín (308.11 km).

3. **Generación de visualizaciones analíticas (`src/visualizador.py`):**
   - _Prompt:_ "Crea una clase VisualizadorCalidadAire con matplotlib que genere tres gráficos de alta resolución (300 DPI): un ranking horizontal de distancia por departamento destacando el umbral crítico de 50 km, un gráfico de dispersión de estaciones vs. distancia y un gráfico de barras de niveles de cobertura."
   - _Validación aplicada:_ Se inspeccionaron las tres figuras exportadas en `docs/` para asegurar legibilidad de etiquetas, leyendas y consistencia con los CSV procesados.

### Decisiones del equipo y reflexión sobre autoría

| #   | Decisión (aceptada / modificada / rechazada)                                          | Cambios realizados por el equipo                                                                                          |
| --- | ------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| 1   | **Modificada:** la estructura de la clase `ExtractorArcGIS` propuesta por la IA       | Ajuste de los nombres reales de campos de cada servicio y comprobación de que las coordenadas caigan dentro del Perú.     |
| 2   | **Aceptada:** cálculo vectorizado de Haversine con `numpy` en `ProcesadorCalidadAire` | Se contrastó la tabla resumen departamental con los datos procesados y se verificaron los valores de distancia obtenidos. |
| 3   | **Modificada:** diseño de los tres gráficos de `VisualizadorCalidadAire`              | Se corrigieron etiquetas, leyendas y resaltado del umbral de 50 km para que fueran consistentes con los CSV procesados.   |

**Reflexión:** la IA propuso estructuras de código; el equipo comprobó los campos reales de los servicios, contrastó los resultados con las tablas procesadas y puede explicar cada módulo.

---

## 8. Conclusiones

1. **Existe una brecha territorial marcada en la vigilancia del aire.** Con el criterio de distancia mínima mayor a 50 km a una estación OEFA, el análisis permite señalar con claridad los departamentos con cobertura insuficiente.
2. **La falta de cobertura es amplia.** Un total de **11 departamentos** no registra estaciones históricas en las capas consultadas, lo que indica que la red actual no alcanza una parte importante del territorio.
3. **Las mayores brechas se concentran en la Amazonía.** Loreto (**532.76 km**), Madre de Dios (**342.81 km**) y San Martín (**308.11 km**) son los departamentos con mayor distancia entre su capital y la estación más cercana, por lo que deben ser prioritarios.
4. **El método es reproducible y trazable.** Al integrar servicios oficiales ArcGIS REST en WGS84, registrar fuente y fecha de cada consulta y usar Haversine vectorizado, cualquier persona puede repetir el flujo (`extractor.py` → `procesador.py` → `visualizador.py` → `mapa_interactivo.py`) y actualizar los resultados.
5. **El producto apoya la toma de decisiones.** Las tablas resumen, las tres figuras y el mapa interactivo permiten identificar rápidamente dónde ampliar o reforzar la red de monitoreo.

**Recomendaciones**

1. Fortalecer la cobertura de la red de monitoreo: Se recomienda priorizar la evaluación e instalación de nuevas estaciones de monitoreo de calidad del aire en los departamentos que presentan mayores brechas de cobertura, especialmente Loreto, Madre de Dios y San Martín. Esto permitiría reducir las distancias entre los centros urbanos y los puntos de vigilancia ambiental.

2. Actualizar periódicamente la información: Es conveniente ejecutar nuevamente el proceso de extracción y análisis de datos de manera periódica, con el propósito de mantener actualizada la información sobre la distribución de las estaciones de monitoreo y detectar posibles cambios en la cobertura territorial.

3. Integrar nuevas fuentes de información: Para obtener un diagnóstico más completo de la vigilancia de la calidad del aire en el Perú, se recomienda incorporar información de otras instituciones y redes de monitoreo, como SENAMHI, además de las estaciones administradas por OEFA. Esto permitiría ampliar el alcance del análisis y obtener una visión más representativa de la cobertura nacional.

4. Complementar el análisis espacial con indicadores ambientales: En futuras versiones del proyecto, sería conveniente incorporar mediciones de contaminantes atmosféricos, como material particulado (PM2.5 y PM10), dióxido de nitrógeno (NO₂) y otros indicadores de calidad del aire. De esta manera, no solo se identificarían las zonas alejadas de las estaciones, sino también aquellas que requieren mayor atención por sus condiciones ambientales.

5. Utilizar los resultados como herramienta de planificación: Se recomienda aprovechar las tablas estadísticas, los gráficos y el mapa interactivo como instrumentos de apoyo para identificar zonas prioritarias y orientar futuras decisiones relacionadas con la ampliación y distribución de la infraestructura de monitoreo ambiental.

---

## 9. Limitaciones

1. Alcance de las fuentes de información: El análisis utiliza únicamente las estaciones de monitoreo publicadas en las capas consultadas del OEFA y los centros poblados obtenidos del IGN/IDEP. Por ello, pueden existir otras estaciones pertenecientes a diferentes instituciones que no estén consideradas en los resultados.

2. Distancia geográfica como indicador de cobertura: El cálculo mediante la fórmula de Haversine determina la distancia en línea recta entre las capitales departamentales y la estación OEFA más cercana. Sin embargo, no considera las características del terreno, las vías de acceso, las condiciones geográficas ni la distribución real de la población.

3. Umbral de clasificación establecido por el equipo: El valor de 50 km utilizado para identificar una brecha crítica corresponde a un criterio definido para este proyecto con fines de análisis comparativo. No representa un límite establecido por una normativa ambiental ni garantiza que una estación ubicada a menor distancia proporcione una cobertura adecuada.

4. Dependencia de la disponibilidad y actualización de los servicios web: Los resultados están sujetos a la información publicada por OEFA e IGN/IDEP al momento de realizar las consultas. Cualquier modificación, actualización, eliminación de registros o interrupción de los servicios ArcGIS REST podría afectar la extracción y los resultados del procesamiento.

5. Ausencia de mediciones directas de contaminación: El proyecto evalúa la distribución geográfica de las estaciones de monitoreo, pero no analiza las concentraciones de contaminantes atmosféricos ni determina los niveles de exposición de la población. Por tanto, una mayor distancia a una estación no implica necesariamente una mayor contaminación ambiental.
