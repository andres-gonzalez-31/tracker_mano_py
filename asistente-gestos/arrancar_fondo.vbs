Set fso = CreateObject("Scripting.FileSystemObject")
carpeta = fso.GetParentFolderName(WScript.ScriptFullName)
Set sh = CreateObject("WScript.Shell")
sh.CurrentDirectory = carpeta
sh.Run "cmd /c git pull --ff-only", 0, True
sh.Run "cmd /c .venv\Scripts\python -m pip install -q -r requirements.txt", 0, True
sh.Run """" & carpeta & "\.venv\Scripts\pythonw.exe"" """ & carpeta & "\gestos.py"" --fondo", 0, False
