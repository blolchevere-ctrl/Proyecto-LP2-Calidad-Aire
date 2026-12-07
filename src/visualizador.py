import os
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D


class VisualizadorCalidadAire:
    """Genera gráficos analíticos sobre cobertura y brechas de monitoreo de aire en el Perú."""

    def __init__(self, df_resumen: pd.DataFrame, df_centros: pd.DataFrame, carpeta_salida: str = "docs"):
        self.df_resumen = df_resumen.copy()
        self.df_centros = df_centros.copy()
        self.carpeta_salida = carpeta_salida
        os.makedirs(self.carpeta_salida, exist_ok=True)
        plt.rcParams["font.sans-serif"] = "DejaVu Sans"
        plt.rcParams["axes.edgecolor"] = "#CCCCCC"
        plt.rcParams["axes.linewidth"] = 0.8

    def grafico_brecha_departamental(
        self,
        nombre_archivo: str = "fig1_brecha_departamental.png",
        mostrar: bool = False
    ) -> str:
        """Gráfico de barras horizontales con la distancia a la estación OEFA más cercana por departamento."""
        df = self.df_resumen.sort_values("distancia_promedio_km", ascending=True).copy()
        colores = ["#D9534F" if est == 0 else "#2B6CB0" for est in df["total_estaciones"]]

        fig, ax = plt.subplots(figsize=(11, 8.5))
        barras = ax.barh(df["departamento_norm"], df["distancia_promedio_km"], color=colores, height=0.72)

        ax.axvline(50, color="#B7791F", linestyle="--", linewidth=1.2)

        for barra, (_, fila) in zip(barras, df.iterrows()):
            ancho = barra.get_width()
            etiqueta = f" {ancho:.1f} km ({int(fila['total_estaciones'])} est.)"
            ax.text(
                ancho + 6,
                barra.get_y() + barra.get_height() / 2,
                etiqueta,
                va="center",
                fontsize=8.5,
                color="#222222"
            )

        ax.set_xlim(0, df["distancia_promedio_km"].max() * 1.22)
        ax.set_xlabel("Distancia a la estación OEFA más cercana (km)", fontsize=10, fontweight="bold")
        ax.set_title(
            "Brecha Geográfica de Monitoreo de Calidad del Aire por Departamento\n"
            "(Capitales departamentales IGN/IDEP vs. Estaciones históricas OEFA)",
            fontsize=12,
            fontweight="bold",
            pad=14
        )
        ax.grid(axis="x", linestyle=":", alpha=0.6)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        leyenda = [
            Patch(facecolor="#D9534F", label="Sin estaciones OEFA registradas (0)"),
            Patch(facecolor="#2B6CB0", label="Con al menos 1 estación OEFA"),
            Line2D([0], [0], color="#B7791F", linestyle="--", linewidth=1.2, label="Umbral vacío crítico (50 km)")
        ]
        ax.legend(handles=leyenda, loc="lower right", frameon=True, fontsize=9)

        ruta = os.path.join(self.carpeta_salida, nombre_archivo)
        plt.tight_layout()
        plt.savefig(ruta, dpi=300)
        if mostrar:
            plt.show()
        else:
            plt.close(fig)
        return ruta

    def grafico_estaciones_vs_distancia(
        self,
        nombre_archivo: str = "fig2_estaciones_vs_distancia.png",
        mostrar: bool = False
    ) -> str:
        """Gráfico de dispersión entre cantidad de estaciones OEFA y distancia de cobertura."""
        df = self.df_resumen.copy()

        fig, ax = plt.subplots(figsize=(10, 6))
        colores = ["#D9534F" if d > 50 else "#2F855A" for d in df["distancia_promedio_km"]]

        ax.scatter(
            df["total_estaciones"],
            df["distancia_promedio_km"],
            c=colores,
            s=95,
            alpha=0.88,
            edgecolors="#1A202C",
            linewidth=0.8,
            zorder=3
        )
        ax.axhline(50, color="#B7791F", linestyle="--", linewidth=1.2)

        destacados = {
            "LORETO", "MADRE DE DIOS", "SAN MARTIN", "AMAZONAS",
            "LIMA", "LA LIBERTAD", "CUSCO", "APURIMAC", "UCAYALI"
        }
        for _, fila in df.iterrows():
            dep = fila["departamento_norm"]
            if dep in destacados:
                ax.annotate(
                    dep,
                    (fila["total_estaciones"], fila["distancia_promedio_km"]),
                    textcoords="offset points",
                    xytext=(6, 4),
                    fontsize=8.5,
                    fontweight="bold",
                    color="#2D3748"
                )

        ax.set_xlabel("Total de estaciones de calidad del aire OEFA en el departamento", fontsize=10, fontweight="bold")
        ax.set_ylabel("Distancia desde capital departamental (km)", fontsize=10, fontweight="bold")
        ax.set_title(
            "Concentración de Estaciones OEFA vs. Distancia de Cobertura Urbana",
            fontsize=12,
            fontweight="bold",
            pad=12
        )
        ax.grid(True, linestyle=":", alpha=0.6, zorder=0)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        leyenda = [
            Patch(facecolor="#D9534F", label="Vacío crítico (> 50 km)"),
            Patch(facecolor="#2F855A", label="Cobertura cercana/media (<= 50 km)"),
            Line2D([0], [0], color="#B7791F", linestyle="--", linewidth=1.2, label="Umbral 50 km")
        ]
        ax.legend(handles=leyenda, loc="upper right", frameon=True, fontsize=9)

        ruta = os.path.join(self.carpeta_salida, nombre_archivo)
        plt.tight_layout()
        plt.savefig(ruta, dpi=300)
        if mostrar:
            plt.show()
        else:
            plt.close(fig)
        return ruta

    def grafico_niveles_cobertura(
        self,
        nombre_archivo: str = "fig3_niveles_cobertura.png",
        mostrar: bool = False
    ) -> str:
        """Gráfico resumen de capitales departamentales según nivel de proximidad a estaciones."""
        orden = [
            "Cobertura cercana (<=10 km)",
            "Cobertura media (10-50 km)",
            "Vacío crítico (>50 km)"
        ]
        conteo = self.df_centros["nivel_cobertura"].value_counts().reindex(orden, fill_value=0)
        colores = ["#2F855A", "#3182CE", "#D9534F"]

        fig, ax = plt.subplots(figsize=(8.5, 5))
        barras = ax.bar(conteo.index, conteo.values, color=colores, width=0.52)

        for barra in barras:
            alto = barra.get_height()
            pct = (alto / len(self.df_centros)) * 100
            ax.text(
                barra.get_x() + barra.get_width() / 2,
                alto + 0.4,
                f"{int(alto)} ({pct:.1f}%)",
                ha="center",
                fontsize=10,
                fontweight="bold"
            )

        ax.set_ylim(0, conteo.max() + 3)
        ax.set_ylabel("Número de capitales departamentales", fontsize=10, fontweight="bold")
        ax.set_title(
            "Clasificación de Capitales Departamentales según Cercanía a Estaciones OEFA",
            fontsize=11.5,
            fontweight="bold",
            pad=12
        )
        ax.grid(axis="y", linestyle=":", alpha=0.6)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

        ruta = os.path.join(self.carpeta_salida, nombre_archivo)
        plt.tight_layout()
        plt.savefig(ruta, dpi=300)
        if mostrar:
            plt.show()
        else:
            plt.close(fig)
        return ruta


if __name__ == "__main__":
    df_resumen = pd.read_csv("data/resumen_departamental_aire.csv")
    df_centros = pd.read_csv("data/centros_poblados_brecha_aire.csv")

    viz = VisualizadorCalidadAire(df_resumen, df_centros, carpeta_salida="docs")
    r1 = viz.grafico_brecha_departamental()
    r2 = viz.grafico_estaciones_vs_distancia()
    r3 = viz.grafico_niveles_cobertura()

    print("Gráficos generados exitosamente:")
    print("-", r1)
    print("-", r2)
    print("-", r3)