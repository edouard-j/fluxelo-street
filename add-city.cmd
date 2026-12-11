@echo off
REM STREET - ajout d'un territoire (voir AJOUTER_VILLE.md)
cd /d "%~dp0"
".venv\Scripts\python.exe" "scripts\add_city.py" %*
