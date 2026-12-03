@echo off
(
  cd /d "%~dp0"
  echo Ventanas abiertas y el programa de cada una:
  echo.
  "%~dp0.venv\Scripts\python.exe" "%~dp0gestos.py" --ventanas
  echo.
  pause
  exit /b
)
