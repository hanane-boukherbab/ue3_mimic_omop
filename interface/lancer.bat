@echo off
REM ============================================================
REM  Lance l'Explorateur IRA : petit serveur web local (Python)
REM  puis ouvre la page dans le navigateur.
REM  Laisser cette fenetre ouverte ; la fermer pour arreter.
REM ============================================================
cd /d "%~dp0"
start "" http://localhost:8000
python -m http.server 8000
