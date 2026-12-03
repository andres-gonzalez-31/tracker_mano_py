@echo off
rem Todo va dentro de un bloque para que Windows lo lea completo antes de actualizar.
(
  cd /d "%~dp0"
  git rev-parse --is-inside-work-tree >nul 2>&1 && (
    echo Buscando actualizaciones en GitHub...
    git pull --ff-only
  )
  if not exist .venv (
    echo Creando entorno de Python, la primera vez tarda unos minutos...
    py -3.12 -m venv .venv 2>nul || py -3 -m venv .venv
    .venv\Scripts\python -m pip install --upgrade pip
  )
  .venv\Scripts\python -m pip install -q -r requirements.txt
  exit /b
)
