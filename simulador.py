"""ZeroWaste AI. Simulación y planificación de inventario."""
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

import pandas as pd
from motor import normalizar_unidad


def _numero(valor, campo):
    # Se admite coma o punto decimal, sin separadores de miles.
    try:
        numero = Decimal(str(valor).strip().replace(",", "."))
    except InvalidOperation:
        raise ValueError(f"{campo} debe ser un número.") from None
    if not numero.is_finite() or numero < 0:
        raise ValueError(f"{campo} debe ser finito y no negativo.")
    return numero


def _cantidad(valor, unidad):
    numero = _numero(valor, "La cantidad")
    if unidad == "unidades" and numero != numero.to_integral_value():
        raise ValueError("Ingresa una cantidad entera de unidades.")
    if numero.as_tuple().exponent < -3 and numero != round(numero, 3):
        raise ValueError("Usa como máximo tres decimales para kg o litros.")
    return numero


def _salida(numero, unidad):
    return int(numero) if unidad == "unidades" else float(numero)


def simular_escenario(demanda, produccion, costo_unitario, inventario=0,
                      unidad="unidades"):
    """Usa la misma medida para todas las cantidades y el costo por medida."""
    unidad = normalizar_unidad(unidad)
    demanda = _cantidad(demanda, unidad)
    produccion = _cantidad(produccion, unidad)
    inventario = _cantidad(inventario, unidad)
    costo = _numero(costo_unitario, "El costo")

    disponibles = produccion + inventario
    excedentes = max(Decimal(0), disponibles - demanda)
    faltantes = max(Decimal(0), demanda - disponibles)
    sugerencia = max(Decimal(0), demanda - inventario)
    riesgo = (excedentes * costo).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    if excedentes > 0:
        estado = "Posible sobreproducción"
    elif faltantes > 0:
        estado = "Posible demanda insatisfecha"
    else:
        estado = "Producción equilibrada"

    return {
        "demanda": _salida(demanda, unidad),
        "produccion": _salida(produccion, unidad),
        "inventario": _salida(inventario, unidad),
        "disponibles": _salida(disponibles, unidad),
        "excedentes": _salida(excedentes, unidad),
        "faltantes": _salida(faltantes, unidad),
        "costo_riesgo": float(riesgo),
        "produccion_sugerida": _salida(sugerencia, unidad),
        "estado": estado
    }


def planificar_produccion(pronostico, inventario=0, unidad="unidades"):
    """Descuenta el inventario disponible en orden de fecha, sin caducidad."""
    unidad = normalizar_unidad(unidad)
    restante = _cantidad(inventario, unidad)
    dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes",
            "Sábado", "Domingo"]
    columnas = ["Fecha", "Demanda estimada"]
    if pronostico.empty or not set(columnas).issubset(pronostico.columns):
        raise ValueError("Se necesita un pronóstico con Fecha y Demanda estimada.")

    tabla = pronostico[columnas].copy()
    tabla["Fecha"] = pd.to_datetime(tabla["Fecha"], errors="coerce").dt.normalize()
    if tabla["Fecha"].isna().any() or tabla["Fecha"].duplicated().any():
        raise ValueError("El pronóstico requiere una fecha válida y única por día.")

    plan = []
    total = Decimal(0)
    for fecha, valor in tabla.sort_values("Fecha").itertuples(index=False, name=None):
        demanda = _cantidad(valor, unidad)
        utilizado = min(restante, demanda)
        produccion = demanda - utilizado
        restante -= utilizado
        total += produccion
        plan.append({
            "fecha": fecha.strftime("%d/%m/%Y"),
            "dia": dias[fecha.weekday()],
            "demanda": _salida(demanda, unidad),
            "inventario_utilizado": _salida(utilizado, unidad),
            "produccion": _salida(produccion, unidad),
            "inventario_restante": _salida(restante, unidad)
        })

    return {
        "plan": plan,
        "total_produccion": _salida(total, unidad),
        "inventario_restante": _salida(restante, unidad)
    }


if __name__ == "__main__":
    print("ZERO WASTE AI - PRUEBAS DEL SIMULADOR")
    pan = simular_escenario(270, 300, 0.75, 50)
    assert pan["excedentes"] == 80 and pan["costo_riesgo"] == 60
    print(f"Croissants: sobran {pan['excedentes']} unidades. Riesgo de ${pan['costo_riesgo']:.2f}")

    arroz = simular_escenario("17,5", 15, 2, 1.25, "kg")
    assert arroz["faltantes"] == 1.25
    print(f"Arroz: faltan {arroz['faltantes']} kg")

    leche = simular_escenario(8.75, 7.5, 0.85, 1.25, "L")
    assert leche["excedentes"] == leche["faltantes"] == 0
    print(f"Leche: {leche['disponibles']} L disponibles. Demanda cubierta.")

    pronostico = pd.DataFrame({
        "Fecha": pd.date_range("2026-11-30", periods=7),
        "Demanda estimada": [1.25] * 7
    })
    resumen = planificar_produccion(pronostico, "2,5", "litros")
    assert resumen["total_produccion"] == 6.25
    assert [fila["produccion"] for fila in resumen["plan"]] == [0, 0] + [1.25] * 5
    print(f"Plan semanal de leche con 2,5 L iniciales: reponer {resumen['total_produccion']} L")
    print("Pruebas completadas correctamente.")
