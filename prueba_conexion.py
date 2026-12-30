"""Comprueba la conexión con un Excel incluido y dos CSV de prueba."""
from pathlib import Path
from io import BytesIO
from conexion_web import cargar, iniciar, preguntar, medida_archivo
datos = Path(__file__).resolve().parent / "datos"
archivo = BytesIO((datos / "cafeteria.xlsx").read_bytes())
archivo.name = "cafeteria.xlsx"
ventas, medidas = cargar(archivo)
sesion = iniciar(ventas, medidas, "MUFFIN", "unidades", 0.75, 20, "Cafetería", "preparar")
r = sesion["resultado"]
if r["total"] != 168 or sesion["plan"]["total_produccion"] != 148:
    raise ValueError("Revisar pronóstico de MUFFIN y plan.")
respuesta = preguntar(sesion, "¿Qué pasa si preparo 200 muffins?")
print(respuesta)
if "52" not in respuesta or "39.00" not in respuesta:
    raise ValueError("Revisar la simulación del excedente.")
for nombre in ("falta_medida.csv", "mezcla_medidas.csv"):
    _, medidas = cargar(datos / nombre)
    try:
        medida_archivo("LIMONADA", medidas)
    except ValueError as error:
        print(nombre, error)
    else:
        raise ValueError("Debió rechazarse " + nombre)
print("Conexión verificada. Falta comprobar la interfaz de Streamlit por separado.")
