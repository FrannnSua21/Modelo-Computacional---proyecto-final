@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%CD%\results\gl"
python -c "import numpy, pyglet; assert pyglet.version.startswith('2.1.')" >nul 2>&1
if errorlevel 1 (
  echo Instalando dependencias del visor...
  python -m pip install --upgrade --target results\gl "numpy>=1.26,<3" "pyglet>=2.1,<2.2"
  if errorlevel 1 goto fail
)
python -m visor %*
if not errorlevel 1 exit /b 0
:fail
echo Revisa Python, la conexion inicial y el controlador OpenGL.
pause
exit /b 1
