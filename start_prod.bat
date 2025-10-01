@echo off
title 🚀 PROD MODE : Daphne + Redis + Static

REM Aller dans le dossier du projet basé sur le .bat
cd /d %~dp0

echo 🧼 Collecte des fichiers statiques...
python manage.py collectstatic --noinput

echo 🚀 Lancement de Redis Server...
start "Redis Server" "C:\Program Files\Redis\redis-server.exe"

timeout /t 2 > nul

echo 🌐 Lancement de Daphne (WebSocket + Static)...
start "Daphne Server" cmd /k "daphne epedu.asgi:application"

echo ✅ Tout est prêt sur http://127.0.0.1:8000

pause
