import pandas as pd
import unicodedata
import re
from pathlib import Path


# ZeroWaste AI
# Adaptador de bases de datos comerciales


def normalizar_texto(texto):

    texto = str(texto).lower().strip()

    texto = unicodedata.normalize("NFD", texto)

    texto = "".join(
        letra for letra in texto
        if unicodedata.category(letra) != "Mn"
    )

    texto = re.sub(r"[_\-]+", " ", texto)
    texto = re.sub(r"\s+", " ", texto)

    return texto.strip()


# Identificar las columnas necesarias
def identificar_columnas(datos):

    equivalencias = {

        "date": [
            "date", "fecha", "fecha de venta",
            "fecha venta", "dia", "sale date",
            "fecha de compra", "fecha transaccion"
        ],

        "article": [
            "article", "producto", "articulo",
            "product", "nombre producto",
            "nombre del producto", "plato",
            "item", "alimento", "descripcion",
            "mercaderia", "product name"
        ],

        "Quantity": [
            "quantity", "cantidad", "unidades",
            "cantidad vendida", "unidades vendidas",
            "cantidad de ventas", "qty",
            "volumen vendido", "cantidad ventas"
        ]
    }

    columnas = {}

    for destino, opciones in equivalencias.items():

        coincidencias = [
            columna for columna in datos.columns
            if normalizar_texto(columna) in opciones
        ]

        if not coincidencias:
            raise ValueError(
                f"No se encontró una columna para {destino}."
            )

        if len(coincidencias) > 1:
            raise ValueError(
                f"Hay varias columnas posibles para {destino}: "
                f"{coincidencias}"
            )

        columnas[coincidencias[0]] = destino

    return columnas


# Adaptar los datos al formato del motor
def adaptar_datos(datos):

    datos = datos.copy()

    columnas = identificar_columnas(datos)

    datos = datos.rename(columns=columnas)

    datos = datos.dropna(
        subset=["date", "article", "Quantity"]
    ).copy()

    datos["article"] = (
        datos["article"]
        .astype(str)
        .str.strip()
        .str.upper()
        .str.replace(r"\s+", " ", regex=True)
    )

    datos = datos[
        datos["article"].str.contains(
            r"[^\W_]", regex=True, na=False
        )
    ].copy()

    datos["Quantity"] = pd.to_numeric(
        datos["Quantity"]
        .astype(str)
        .str.replace(",", ".", regex=False),
        errors="coerce"
    )

    datos = datos.dropna(subset=["Quantity"])

    if datos.empty:
        raise ValueError(
            "No existen registros válidos para analizar."
        )

    return datos.reset_index(drop=True)


# Cargar archivos comerciales
def cargar_datos(archivo):

    nombre = getattr(archivo, "name", archivo)
    extension = Path(nombre).suffix.lower()

    if extension == ".csv":

        datos = pd.read_csv(
            archivo,
            sep=None,
            engine="python"
        )

    elif extension == ".xlsx":

        datos = pd.read_excel(
            archivo,
            engine="openpyxl"
        )

    else:
        raise ValueError(
            "Formato no compatible. Utiliza CSV o XLSX."
        )

    return adaptar_datos(datos)


# Prueba de funcionamiento
if __name__ == "__main__":

    print("\n===== ZERO WASTE AI =====")
    print("ADAPTADOR DE DATOS\n")

    ventas = cargar_datos("datos/Bakery sales.csv")

    print("Archivo procesado correctamente.")
    print("Registros válidos:", len(ventas))
    print("Productos detectados:", ventas["article"].nunique())

    print("\nPrimeros registros:")

    print(
        ventas[["date", "article", "Quantity"]]
        .head(10)
        .to_string(index=False)
    )