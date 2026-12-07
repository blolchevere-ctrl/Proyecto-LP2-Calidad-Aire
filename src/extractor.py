import requests
import urllib3
import pandas as pd
from datetime import datetime
from typing import Optional

# Silencia advertencias SSL frecuentes en portales estatales peruanos
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


class ExtractorArcGIS:
    """Clase reutilizable para extraer datos de servicios ArcGIS REST y registrar metadatos."""

    def __init__(
        self,
        nombre_fuente: str,
        url: str,
        condiciones_uso: str,
        verify_ssl: bool = False
    ):
        self.nombre_fuente = nombre_fuente
        self.url = url
        self.condiciones_uso = condiciones_uso
        self.verify_ssl = verify_ssl
        self.metadatos = {}

    def obtener_datos(
        self,
        where: str = "1=1",
        out_fields: str = "*",
        limite_registros: Optional[int] = None,
        timeout: int = 30
    ) -> pd.DataFrame:
        """Consulta el endpoint ArcGIS REST y retorna un DataFrame con atributos y coordenadas WGS84."""
        if not isinstance(where, str) or not where.strip():
            raise ValueError("El parámetro 'where' debe ser una cadena de texto no vacía.")

        parametros = {
            "where": where,
            "outFields": out_fields,
            "outSR": 4326,
            "f": "json"
        }
        if limite_registros is not None:
            parametros["resultRecordCount"] = limite_registros

        self.metadatos = {
            "fuente": self.nombre_fuente,
            "url": self.url,
            "fecha_consulta": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "parametros": parametros,
            "condiciones_uso": self.condiciones_uso
        }

        try:
            respuesta = requests.get(
                self.url,
                params=parametros,
                timeout=timeout,
                verify=self.verify_ssl
            )

            if respuesta.status_code != 200:
                print(f"[{self.nombre_fuente}] Error HTTP: {respuesta.status_code}")
                return pd.DataFrame()

            try:
                datos = respuesta.json()
            except ValueError:
                print(f"[{self.nombre_fuente}] Error: La respuesta no es un JSON válido.")
                return pd.DataFrame()

            if "error" in datos:
                print(f"[{self.nombre_fuente}] Error de la API: {datos['error']}")
                return pd.DataFrame()

            features = datos.get("features")
            if not features or not isinstance(features, list):
                print(f"[{self.nombre_fuente}] Sin registros o estructura inesperada.")
                return pd.DataFrame()

            registros = []
            for item in features:
                fila = item.get("attributes", {}).copy()
                geom = item.get("geometry")
                if isinstance(geom, dict):
                    fila["longitud"] = geom.get("x")
                    fila["latitud"] = geom.get("y")
                registros.append(fila)

            df = pd.DataFrame(registros)
            print(f"[{self.nombre_fuente}] Extracción exitosa: {len(df)} registros.")
            return df

        except requests.exceptions.Timeout:
            print(f"[{self.nombre_fuente}] Error: Tiempo de espera agotado ({timeout}s).")
        except requests.exceptions.ConnectionError:
            print(f"[{self.nombre_fuente}] Error: No se pudo conectar con el servidor.")
        except requests.exceptions.RequestException as e:
            print(f"[{self.nombre_fuente}] Error inesperado: {e}")

        return pd.DataFrame()


if __name__ == "__main__":
    # 1. OEFA - Estaciones de Calidad de Aire (PIFA)
    url_oefa = "https://pifa.oefa.gob.pe/arcgis/rest/services/VIG_MON/SERV_VIGILANCIA_AMB_HIST/MapServer/0/query"
    ext_oefa = ExtractorArcGIS(
        nombre_fuente="OEFA - Estaciones de Calidad de Aire",
        url=url_oefa,
        condiciones_uso="Datos abiertos del Portal Interactivo de Fiscalización Ambiental (OEFA)."
    )
    df_oefa = ext_oefa.obtener_datos()

    # 2. IGN/IDEP - Centros Poblados (muestra de 50 para inspección)
    url_idep = "https://www.idep.gob.pe/geoportal/rest/services/DATOS_GEOESPACIALES/CENTROS_POBLADOS/MapServer/0/query"
    ext_idep = ExtractorArcGIS(
        nombre_fuente="IGN/IDEP - Centros Poblados",
        url=url_idep,
        condiciones_uso="Datos geoespaciales abiertos (IDEP/IGN)."
    )
    df_idep = ext_idep.obtener_datos(limite_registros=50)

    print("\n=== COLUMNAS OEFA ===")
    print(df_oefa.columns.tolist())
    if not df_oefa.empty:
        print(df_oefa.head(2))

    print("\n=== COLUMNAS IGN/IDEP ===")
    print(df_idep.columns.tolist())
    if not df_idep.empty:
        print(df_idep.head(2))