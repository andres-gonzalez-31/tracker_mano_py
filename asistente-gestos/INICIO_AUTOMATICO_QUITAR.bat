@echo off
del "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\AsistenteGestos.vbs" 2>nul
call "%~dp0DETENER_ASISTENTE.bat"
echo Ya no arrancara solo al iniciar sesion.
pause
