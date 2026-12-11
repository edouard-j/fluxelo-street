# STREET - lancement local (serveur sur 127.0.0.1 uniquement)
# Sur un poste qui autorise les scripts PowerShell. Sinon : start.cmd
Set-Location -LiteralPath $PSScriptRoot
& ".venv\Scripts\python.exe" "scripts\serve.py" @args
