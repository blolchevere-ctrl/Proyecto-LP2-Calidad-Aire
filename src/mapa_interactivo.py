import os
import pandas as pd
import folium

def generar_mapa_brechas(
    ruta_csv: str = "data/centros_poblados_brecha_aire.csv",
    ruta_salida: str = "docs/mapa_brechas_aire.html"
) -> str:
    df = pd.read_csv(ruta_csv)
    os.makedirs(os.path.dirname(ruta_salida), exist_ok=True)

    mapa = folium.Map(location=[-9.19, -75.0152], zoom_start=5, tiles="Esri.WorldGrayCanvas")

    for _, fila in df.iterrows():
        dist = fila["dist_estacion_km"]
        if dist <= 10:
            color = "green"
        elif dist <= 50:
            color = "blue"
        else:
            color = "red"

        popup_html = (
            f"<b>Departamento:</b> {fila['departamento_norm']}<br>"
            f"<b>Capital:</b> {fila.get('CAP_DEP', 'N/D')}<br>"
            f"<b>Distancia a estacion OEFA:</b> {dist} km<br>"
            f"<b>Estacion mas cercana:</b> {fila['estacion_cercana']}<br>"
            f"<b>Estado:</b> {fila['nivel_cobertura']}"
        )

        folium.CircleMarker(
            location=[fila["latitud"], fila["longitud"]],
            radius=8,
            color=color,
            fill=True,
            fill_color=color,
            fill_opacity=0.8,
            popup=folium.Popup(popup_html, max_width=280)
        ).add_to(mapa)

    mapa.save(ruta_salida)
    return ruta_salida


if __name__ == "__main__":
    salida = generar_mapa_brechas()
    print("Mapa interactivo generado en:", salida)