@echo off
REM Lance l'Explorateur IRA : serveur local + navigateur
cd /d "%~dp0"
start "" http://localhost:8000
python -m http.server 8000
