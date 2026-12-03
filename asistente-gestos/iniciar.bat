@echo off
rem Abre el asistente CON la ventana de la camara (para probar y ajustar).
cd /d "%~dp0"
call preparar.bat
.venv\Scripts\python gestos.py
pause
