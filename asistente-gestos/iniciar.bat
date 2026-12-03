@echo off
rem Abre el asistente CON la ventana de la camara (para probar y ajustar).
(
  cd /d "%~dp0"
  call "%~dp0preparar.bat"
  "%~dp0.venv\Scripts\python.exe" "%~dp0gestos.py"
  pause
  exit /b
)
