import re
import unicodedata
import numpy as np
import pandas as pd

try:
    from src.extractor import ExtractorArcGIS
except ModuleNotFoundError:
    from extractor import ExtractorArcGIS


class ProcesadorCalidadAire:
    """Limpia, normaliza e integra datos de OEFA e IGN/IDEP para detectar vacíos de monitoreo."""

    @staticmethod
    def normalizar_texto(texto: object) -> str:
        """Elimina tildes, espacios extra y convierte a mayúsculas usando expresiones regulares."""
        if pd.isna(texto):
            return "SIN DATO"
        cadena = str(texto).strip().upper()
        cadena = unicodedata.normalize("NFKD", cadena).encode("ASCII", "ignore").decode("utf-8")
        cadena = re.sub(r"[^A-Z0-9\s]", "", cadena)
        return re.sub(r"\s+", " ", cadena).strip()

    @staticmethod
    def extraer_ubigeo(codigo: object) -> str:
        """Valida y extrae los 6 primeros dígitos del UBIGEO mediante expresión regular."""
        if pd.isna(codigo):
            return ""
        limpio = re.sub(r"\D", "", str(codigo).strip())
        coincidencia = re.match(r"^(\d{6})", limpio)
        return coincidencia.group(1) if coincidencia else ""

    def limpiar_oefa(self, df_oefa: pd.DataFrame) -> pd.DataFrame:
        """Depura coordenadas, deduplica estaciones y estandariza nombres territoriales de OEFA."""
        df = df_oefa.copy()
        df["ubigeo_6"] = df["UBIGEO"].apply(self.extraer_ubigeo)
        df["departamento_norm"] = df["DEPARTAMENTO"].apply(self.normalizar_texto)
        df["provincia_norm"] = df["PROVINCIA"].apply(self.normalizar_texto)
        df["distrito_norm"] = df["DISTRITO"].apply(self.normalizar_texto)
        df["estacion_norm"] = df["NOMB_ESTACION"].apply(self.normalizar_texto)

        # Filtrar coordenadas válidas dentro del territorio peruano
        df["latitud"] = pd.to_numeric(df["latitud"], errors="coerce")
        df["longitud"] = pd.to_numeric(df["longitud"], errors="coerce")
        df = df.dropna(subset=["latitud", "longitud"])
        df = df[(df["latitud"].between(-18.5, 0.0)) & (df["longitud"].between(-81.5, -68.5))]

        # Eliminar estaciones duplicadas por código/nombre y coordenadas
        df = df.drop_duplicates(subset=["estacion_norm", "ubigeo_6", "latitud", "longitud"])
        return df.reset_index(drop=True)

    def limpiar_idep(self, df_idep: pd.DataFrame) -> pd.DataFrame:
        """Depura centros poblados de IGN/IDEP y extrae el UBIGEO distrital."""
        df = df_idep.copy()
        df["ubigeo_6"] = df["CóDIGO"].apply(self.extraer_ubigeo)
        df["departamento_norm"] = df["DEP"].apply(self.normalizar_texto)
        df["categoria_norm"] = df["CAT_POBLAD"].apply(self.normalizar_texto)

        df["latitud"] = pd.to_numeric(df["latitud"], errors="coerce")
        df["longitud"] = pd.to_numeric(df["longitud"], errors="coerce")
        df = df.dropna(subset=["latitud", "longitud"])
        df = df[(df["latitud"].between(-18.5, 0.0)) & (df["longitud"].between(-81.5, -68.5))]

        df = df.drop_duplicates(subset=["CóDIGO"])
        return df.reset_index(drop=True)

    @staticmethod
    def calcular_distancia_minima_km(
        df_centros: pd.DataFrame,
        df_estaciones: pd.DataFrame
    ) -> pd.DataFrame:
        """Calcula la distancia Haversine (km) desde cada centro poblado a la estación OEFA más cercana."""
        resultado = df_centros.copy()
        if df_estaciones.empty or df_centros.empty:
            resultado["dist_estacion_km"] = np.nan
            resultado["estacion_cercana"] = "SIN ESTACIONES"
            return resultado

        # Conversión a radianes para cálculo vectorial rápido
        lat_cp = np.radians(resultado["latitud"].to_numpy())[:, np.newaxis]
        lon_cp = np.radians(resultado["longitud"].to_numpy())[:, np.newaxis]

        lat_est = np.radians(df_estaciones["latitud"].to_numpy())[np.newaxis, :]
        lon_est = np.radians(df_estaciones["longitud"].to_numpy())[np.newaxis, :]

        dlat = lat_est - lat_cp
        dlon = lon_est - lon_cp
        a = np.sin(dlat / 2.0) ** 2 + np.cos(lat_cp) * np.cos(lat_est) * np.sin(dlon / 2.0) ** 2
        distancias_km = 6371.0 * 2 * np.arcsin(np.sqrt(a))

        idx_min = np.argmin(distancias_km, axis=1)
        resultado["dist_estacion_km"] = np.round(distancias_km[np.arange(len(resultado)), idx_min], 2)
        resultado["estacion_cercana"] = df_estaciones["estacion_norm"].iloc[idx_min].to_numpy()

        # Clasificación de brecha de cobertura
        condiciones = [
            resultado["dist_estacion_km"] <= 10,
            resultado["dist_estacion_km"].between(10, 50, inclusive="right"),
            resultado["dist_estacion_km"] > 50
        ]
        etiquetas = ["Cobertura cercana (<=10 km)", "Cobertura media (10-50 km)", "Vacío crítico (>50 km)"]
        resultado["nivel_cobertura"] = np.select(condiciones, etiquetas, default="Sin clasificar")
        return resultado

    def generar_resumen_departamental(
        self,
        df_centros_analizados: pd.DataFrame,
        df_oefa_limpio: pd.DataFrame
    ) -> pd.DataFrame:
        """Consolida indicadores de estaciones y vacíos de monitoreo por departamento."""
        est_por_dep = (
            df_oefa_limpio.groupby("departamento_norm")
            .agg(
                total_estaciones=("estacion_norm", "count"),
                distritos_monitoreados=("ubigeo_6", "nunique")
            )
            .reset_index()
        )

        cp_por_dep = (
            df_centros_analizados.groupby("departamento_norm")
            .agg(
                total_centros_urbanos=("CóDIGO", "count"),
                centros_sin_cobertura_50km=("dist_estacion_km", lambda s: (s > 50).sum()),
                distancia_promedio_km=("dist_estacion_km", "mean")
            )
            .reset_index()
        )

        resumen = pd.merge(cp_por_dep, est_por_dep, on="departamento_norm", how="left")
        resumen["total_estaciones"] = resumen["total_estaciones"].fillna(0).astype(int)
        resumen["distritos_monitoreados"] = resumen["distritos_monitoreados"].fillna(0).astype(int)
        resumen["distancia_promedio_km"] = resumen["distancia_promedio_km"].round(2)
        resumen["pct_vacio_critico"] = (
            (resumen["centros_sin_cobertura_50km"] / resumen["total_centros_urbanos"]) * 100
        ).round(1)

        return resumen.sort_values(
            by=["total_estaciones", "distancia_promedio_km"],
            ascending=[True, False]
        ).reset_index(drop=True)


if __name__ == "__main__":
    ext_oefa = ExtractorArcGIS(
        nombre_fuente="OEFA - Calidad de Aire",
        url="https://pifa.oefa.gob.pe/arcgis/rest/services/VIG_MON/SERV_VIGILANCIA_AMB_HIST/MapServer/0/query",
        condiciones_uso="Datos abiertos OEFA."
    )
    ext_idep = ExtractorArcGIS(
        nombre_fuente="IGN/IDEP - Centros Poblados Urbanos",
        url="https://www.idep.gob.pe/geoportal/rest/services/DATOS_GEOESPACIALES/CENTROS_POBLADOS/MapServer/0/query",
        condiciones_uso="Datos abiertos IGN/IDEP."
    )

    df_oefa_raw = ext_oefa.obtener_datos()
    # Filtramos centros poblados de jerarquía urbana (Ciudad, Villa, Pueblo)
    df_idep_raw = ext_idep.obtener_datos(where="CAT_POBLAD IN ('CIUDAD', 'VILLA', 'PUEBLO')")

    procesador = ProcesadorCalidadAire()
    df_oefa_clean = procesador.limpiar_oefa(df_oefa_raw)
    df_idep_clean = procesador.limpiar_idep(df_idep_raw)

    df_integrado = procesador.calcular_distancia_minima_km(df_idep_clean, df_oefa_clean)
    df_resumen = procesador.generar_resumen_departamental(df_integrado, df_oefa_clean)

    # Exportar resultados limpios a data/
    df_integrado.to_csv("data/centros_poblados_brecha_aire.csv", index=False, encoding="utf-8-sig")
    df_resumen.to_csv("data/resumen_departamental_aire.csv", index=False, encoding="utf-8-sig")

    print("\n=== RESUMEN DEPARTAMENTAL DE VACÍOS DE MONITOREO ===")
    print(df_resumen.to_string(index=False))