# ZeroWaste AI · Panel local

Extrae toda la carpeta en Windows. Con Python 3.12 y su lanzador py, haz doble clic en Iniciar.bat. La primera ejecución descarga las librerías y crea un entorno propio. Deja la terminal abierta. Visita http://localhost:8501 y usa Ctrl+C en la terminal para terminar.

## Inicio manual en PowerShell

Desde la carpeta que contiene app.py, ejecuta una línea a la vez.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501
~~~

Si tu entorno anterior ya tiene las dependencias, puedes seleccionarlo en VS Code y ejecutar python -m streamlit run app.py. El botón de ejecución de Python por sí solo no inicia Streamlit.

## Uso y pruebas

Al abrir se calcula la semana de MUFFIN. Las demos son simuladas. Cambia el origen, producto, costo o stock en el menú lateral y pulsa Analizar semana. Los cambios eliminan el análisis y el diálogo anterior. En pantallas pequeñas despliega el menú superior izquierdo.

| Caso | Entrada | Resultado esperado |
|---|---|---|
| Cafetería, MUFFIN | $0,75 por pieza y 20 disponibles | Demanda 168, preparar 148. En Asistente IA pregunta «¿Qué pasa si preparo 200 muffins?». Sobran 52 y hay $39 en riesgo. |
| Supermercado, ARROZ | kg, $1,25 y 100,5 disponibles | Demanda 620 kg, reponer 519,5 kg. Con 700 kg adicionales sobran 180,5 kg. |
| Cafetería, LIMONADA | $0,80 por litro y 10,5 disponibles | Demanda aproximada 75,016 L, preparar 64,516 L. |
| Subir archivo | datos/falta_medida.csv y datos/mezcla_medidas.csv por separado | Debe mostrar el problema de unidad e impedir el cálculo. |

Para tus datos usa CSV UTF-8 o primera hoja XLSX de hasta 15 MB con Fecha en formato AAAA-MM-DD, Producto, Cantidad y opcionalmente Unidad. Usa kg, L o unidades de manera consistente para cada producto. Registra los días sin ventas con cero cuando corresponda. El adaptador descarta registros incompletos y cantidades ilegibles. Comprueba el conteo y usa de preferencia 84 días diarios completos por producto. El periodo empieza después de la última venta registrada. Las predicciones históricas de la demo no se desplazan a la fecha actual.

Resumen compara dos configuraciones de Prophet y una referencia semanal por error absoluto medio histórico. Los mismos días sirven para seleccionar el método, por lo que el error no es una prueba independiente. El plan supone inventario vigente y disponibilidad diaria. El simulador muestra costo potencial y no predice pérdidas efectivas. Plan diario permite descargar CSV y TXT.

## Chat y comprobación

Para preguntas abiertas instala y abre Ollama en el equipo que ejecuta Python. Descarga una vez el modelo con ollama pull qwen3:4b-instruct y comprueba con ollama list. Las simulaciones numéricas funcionan sin el servidor. Las respuestas generativas pueden equivocarse. Si se publica en otra máquina, el Ollama de tu PC no se conecta automáticamente.

~~~powershell
.\.venv\Scripts\python.exe prueba_conexion.py
.\.venv\Scripts\python.exe prueba_panel.py
~~~

La prueba adicional verificar_proyecto.py y la opción de panadería de asistente_ia.py requieren datos/Bakery sales.csv de https://www.kaggle.com/datasets/matthieugimbert/french-bakery-daily-sales . Para la suite completa también se requiere Ollama activo. La web permite subir ese CSV. Referencia del código base declarada en el proyecto https://www.kaggle.com/code/gautamchettiar/daily-sales-analysis-visualization-forecasts .

Este paquete incluye una interfaz nueva sobre los módulos proporcionados. Antes de entregar, revisa atribuciones y licencias, documenta las pruebas con capturas propias y prepara el informe y el video. Excluye .venv del archivo que compartas.
