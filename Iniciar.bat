@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto deps
py -3.12 -m venv .venv
if not exist ".venv\Scripts\python.exe" goto fail
:deps
if exist ".venv\instalado.txt" goto start
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip check
if errorlevel 1 goto fail
echo listo > ".venv\instalado.txt"
:start
".venv\Scripts\python.exe" -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501 --browser.serverAddress localhost
if not errorlevel 1 exit /b
:fail
echo Revisa Python 3.12, el lanzador py y tu conexion. Consulta README.md.
pause
