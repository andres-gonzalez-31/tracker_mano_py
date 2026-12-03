@echo off
cd /d "%~dp0"
if not exist asistente.pid (
  echo El asistente no esta corriendo.
  goto :eof
)
set /p PID=<asistente.pid
taskkill /PID %PID% /F >nul 2>&1
del asistente.pid 2>nul
echo Asistente detenido.
