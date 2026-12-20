@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%CD%\results\gl"
python -c "import numpy" >nul 2>&1
if errorlevel 1 (
  echo Instalando NumPy para el atlas...
  python -m pip install --target results\gl "numpy>=1.26,<3"
  if errorlevel 1 goto fail
)
python -m visor.browser %*
if not errorlevel 1 exit /b 0
:fail
echo No se pudo iniciar el atlas. Comprueba Python 3.10 o superior.
pause
exit /b 1
