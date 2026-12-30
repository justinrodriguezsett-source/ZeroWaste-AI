"""ZeroWaste AI. Pronóstico de ventas diarias por producto."""
from pathlib import Path

import numpy as np
import pandas as pd
from prophet import Prophet


def normalizar_unidad(unidad):
    nombres = {
        "unidad": "unidades", "unidades": "unidades", "ud": "unidades",
        "kg": "kg", "kilogramos": "kg", "kilogramo": "kg",
        "kilo": "kg", "kilos": "kg",
        "l": "L", "litro": "L", "litros": "L"
    }
    clave = str(unidad).strip().lower()
    if clave not in nombres:
        raise ValueError("Selecciona unidades, kg o litros.")
    return nombres[clave]


def redondear(cantidades, unidad):
    # Una pieza es indivisible. Para peso y volumen conservamos hasta
    # tres decimales, equivalentes a gramos o mililitros.
    cantidades = cantidades.clip(lower=0)
    if normalizar_unidad(unidad) == "unidades":
        return cantidades.round().astype(int)
    return cantidades.round(3)


def preparar_datos(ventas, producto, unidad="unidades"):
    columnas = ["date", "article", "Quantity"]
    for columna in columnas:
        if columna not in ventas.columns:
            raise ValueError(f"Falta la columna: {columna}")

    datos = ventas.loc[ventas["article"] == producto, columnas].copy()
    if datos.empty:
        raise ValueError("El producto seleccionado no existe.")

    datos["date"] = pd.to_datetime(datos["date"], errors="coerce").dt.normalize()
    texto = datos["Quantity"].astype(str).str.strip().str.replace(",", ".", regex=False)
    datos["Quantity"] = pd.to_numeric(texto, errors="coerce")
    if datos["date"].isna().any() or not np.isfinite(datos["Quantity"]).all():
        raise ValueError("El producto tiene fechas o cantidades inválidas.")
    if normalizar_unidad(unidad) == "unidades" and (datos["Quantity"] % 1 != 0).any():
        raise ValueError("Hay cantidades fraccionarias. Revisa la unidad de medida.")

    datos = datos.groupby("date", as_index=False)["Quantity"].sum()
    datos.columns = ["ds", "y"]
    return datos


def generar_prediccion(datos, metodo, dias=7, unidad="unidades"):
    if not isinstance(dias, int) or not 1 <= dias <= 7:
        raise ValueError("Selecciona entre 1 y 7 días.")
    ultima_fecha = datos["ds"].max()
    fechas = pd.date_range(ultima_fecha + pd.Timedelta(days=1), periods=dias)
    futuro = pd.DataFrame({"ds": fechas})

    if metodo == "Original":
        modelo = Prophet()
        modelo.fit(datos)
        cantidades = modelo.predict(futuro)["yhat"]
    elif metodo == "Ajustado":
        limite = ultima_fecha - pd.Timedelta(days=89)
        recientes = datos[datos["ds"] >= limite]
        modelo = Prophet(
            yearly_seasonality=False, weekly_seasonality=True,
            daily_seasonality=False, changepoint_prior_scale=0.01
        )
        modelo.fit(recientes)
        cantidades = modelo.predict(futuro)["yhat"]
    elif metodo == "Semanal":
        historial = datos.set_index("ds")["y"]
        cantidades = (futuro["ds"] - pd.Timedelta(days=7)).map(historial)
        if cantidades.isna().any():
            raise ValueError("Faltan registros de la semana anterior.")
    else:
        raise ValueError("Método no reconocido.")

    return pd.DataFrame({
        "Fecha": fechas,
        "Demanda estimada": redondear(cantidades, unidad)
    })


def seleccionar_metodo(datos, unidad="unidades"):
    fecha_final = datos["ds"].max()
    inicio = fecha_final - pd.Timedelta(days=27)
    resultados = []
    metodos = ["Original", "Ajustado", "Semanal"]

    # Validación en cuatro semanas consecutivas, sin usar ventas futuras.
    for semana in range(4):
        fecha_inicio = inicio + pd.Timedelta(days=7 * semana)
        fecha_fin = fecha_inicio + pd.Timedelta(days=7)
        entrenamiento = datos[datos["ds"] < fecha_inicio].copy()
        prueba = datos[
            (datos["ds"] >= fecha_inicio) & (datos["ds"] < fecha_fin)
        ].copy()

        if len(entrenamiento) < 30 or prueba.empty:
            continue
        if entrenamiento["ds"].max() != fecha_inicio - pd.Timedelta(days=1):
            continue

        for metodo in ["Original", "Ajustado"]:
            prediccion = generar_prediccion(entrenamiento, metodo, 7, unidad)
            estimaciones = prediccion.set_index("Fecha")["Demanda estimada"]
            prueba[metodo] = prueba["ds"].map(estimaciones)

        historial = entrenamiento.set_index("ds")["y"]
        semanal = (prueba["ds"] - pd.Timedelta(days=7)).map(historial)
        # Excluir las mismas fechas sin referencia para los tres métodos.
        prueba = prueba.loc[semanal.notna()].copy()
        prueba["Semanal"] = redondear(semanal.dropna(), unidad)
        resultados.append(prueba)

    if not resultados:
        raise ValueError("No hay suficiente historial para validar.")
    comparacion = pd.concat(resultados, ignore_index=True).dropna(subset=metodos)
    if len(comparacion) < 7:
        raise ValueError("No hay suficientes días comparables.")

    errores = {}
    for metodo in metodos:
        errores[metodo] = float((comparacion["y"] - comparacion[metodo]).abs().mean())

    disponibles = errores.copy()
    ultima_semana = pd.date_range(end=fecha_final, periods=7)
    if not ultima_semana.isin(datos["ds"]).all():
        disponibles.pop("Semanal")
    mejor_metodo = min(disponibles, key=disponibles.get)
    return mejor_metodo, errores, len(comparacion)


def analizar_producto(ventas, producto, dias=7, unidad="unidades"):
    """La cantidad histórica y el pronóstico usan la misma unidad, sin conversión."""
    unidad = normalizar_unidad(unidad)
    datos = preparar_datos(ventas, producto, unidad)
    metodo, errores, evaluados = seleccionar_metodo(datos, unidad)
    pronostico = generar_prediccion(datos, metodo, dias, unidad)
    cantidades = pronostico["Demanda estimada"]
    total = cantidades.sum()
    return {
        "producto": producto,
        "unidad": unidad,
        "metodo": metodo,
        "errores": errores,
        "mae": errores[metodo],
        "dias_evaluados": evaluados,
        "pronostico": pronostico,
        "total": int(total) if unidad == "unidades" else round(float(total), 3),
        "promedio": float(cantidades.mean())
    }


if __name__ == "__main__":
    ruta = Path(__file__).resolve().parent / "datos" / "Bakery sales.csv"
    if ruta.is_file():
        ventas = pd.read_csv(ruta)
        resultado = analizar_producto(ventas, "CROISSANT", 7)
        print("Producto:", resultado["producto"])
        for metodo, error in resultado["errores"].items():
            print(metodo, "- MAE:", round(error, 2))
        print("Método elegido:", resultado["metodo"])
        print("Error medio:", round(resultado["mae"], 2))
        print("Días evaluados:", resultado["dias_evaluados"])
        print(resultado["pronostico"].to_string(index=False))
        print("Demanda total:", resultado["total"], resultado["unidad"])
        print("Promedio diario:", round(resultado["promedio"], 2))

    print("\nPRUEBAS CON DATOS SIMULADOS")
    for producto, cantidad, unidad in [
        ("PAN", 10, "unidades"), ("ARROZ", 2.5, "kg"), ("LECHE", 1.25, "L")
    ]:
        ejemplo = pd.DataFrame({
            "date": pd.date_range("2026-01-01", periods=84),
            "article": producto, "Quantity": cantidad
        })
        prueba = analizar_producto(ejemplo, producto, 7, unidad)
        assert prueba["total"] == cantidad * 7, producto
        print(producto, prueba["total"], prueba["unidad"])
