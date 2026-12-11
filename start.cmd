@echo off
REM STREET - lancement local (serveur sur 127.0.0.1 uniquement)
cd /d "%~dp0"
".venv\Scripts\python.exe" "scripts\serve.py" %*
