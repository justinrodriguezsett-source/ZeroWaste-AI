"""Integración entre la interfaz web y el motor de ZeroWaste AI."""
from pathlib import Path
from tempfile import TemporaryDirectory
import math
from adaptador import cargar_datos
from motor import analizar_producto, normalizar_unidad
from simulador import planificar_produccion, simular_escenario
import asistente_ia as chat


def cargar(archivo):
    """Acepta una ruta o el objeto de st.file_uploader."""
    if isinstance(archivo, (str, Path)):
        ruta = Path(archivo)
        return cargar_datos(ruta), chat.leer_medidas(ruta)
    sufijo = Path(archivo.name).suffix.lower()
    if sufijo not in {".csv", ".xlsx"}:
        raise ValueError("Elige CSV o XLSX.")
    with TemporaryDirectory() as carpeta:
        ruta = Path(carpeta) / ("ventas" + sufijo)
        ruta.write_bytes(archivo.getvalue())
        return cargar(ruta)


def medida_archivo(producto, medidas):
    if not medidas:
        return None
    valores = medidas.get(chat.clave_producto(producto))
    if not valores or "" in valores:
        raise ValueError(f"Faltan medidas de {producto}. Completa la columna Unidad.")
    distintas = {normalizar_unidad(v) for v in valores}
    if len(distintas) != 1:
        raise ValueError(f"{producto} mezcla varias medidas. Separa los registros.")
    return distintas.pop()


def advertencia(producto, unidad):
    habituales = chat.HABITUALES.get(chat.clave_producto(producto))
    if habituales and normalizar_unidad(unidad) not in habituales:
        return f"Medida poco habitual para {producto}. Confirma la medida del historial."
    return ""


def iniciar(ventas, medidas, producto, unidad, costo, inventario, negocio, accion,
            confirmar=False):
    u = normalizar_unidad(unidad)
    original = medida_archivo(producto, medidas)
    if original and original != u:
        raise ValueError(f"El archivo registra {producto} en {original}.")
    aviso = advertencia(producto, u)
    if aviso and not confirmar:
        raise ValueError(aviso)
    costo = float(str(costo).replace(",", "."))
    if not math.isfinite(costo) or costo < 0:
        raise ValueError("Revisa el costo.")
    stock = simular_escenario(0, 0, costo, inventario, u)["inventario"]
    r = analizar_producto(ventas, producto, 7, unidad=u)
    h = chat.crear_asistente(r, negocio, accion)
    h[0]["content"] += (f"\nInventario inicial: {stock} {u}. Costo por medida: ${costo}. "
                        "Las simulaciones no cambian el inventario. No inventes conversiones.")
    return dict(resultado=r, costo=costo, inventario=stock, accion=accion, historial=h,
                informe=chat.generar_recomendaciones(r, stock, costo, negocio, accion),
                plan=planificar_produccion(r["pronostico"], stock, u))


def preguntar(sesion, pregunta):
    pregunta = pregunta.strip()
    if not pregunta:
        raise ValueError("Escribe una pregunta.")
    mensajes = sesion["historial"]
    respuesta = chat.consultar_simulacion(pregunta, sesion["resultado"], sesion["costo"],
                                           sesion["inventario"], sesion["accion"])
    if respuesta is None:
        return chat.responder_ia(pregunta, mensajes)
    mensajes.extend([{"role":"user", "content":pregunta},
                     {"role":"assistant", "content":respuesta}])
    return respuesta
