@echo off
rem Deja el asistente arrancando solo, en segundo plano, cada vez que inicias sesion en Windows.
(
  cd /d "%~dp0"
  call "%~dp0preparar.bat"
  echo CreateObject^("WScript.Shell"^).Run "wscript ""%~dp0arrancar_fondo.vbs""", 0, False> "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\AsistenteGestos.vbs"
  echo.
  echo Listo: el asistente arrancara solo al iniciar sesion.
  echo Lo arranco ahora mismo en segundo plano...
  wscript "%~dp0arrancar_fondo.vbs"
  pause
  exit /b
)
