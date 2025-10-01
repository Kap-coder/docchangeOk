@echo off
title 🧪 DEV MODE : Django avec runserver + Redis

REM Aller dans le dossier du projet basé sur l'emplacement du .bat
cd /d %~dp0

echo 🚀 Lancement de Redis Server...
start "Redis Server" "C:\Program Files\Redis\redis-server.exe"

timeout /t 2 > nul

echo 🌐 Lancement du serveur Django (mode dev) sur port 8000...
start "Django Dev" cmd /k "python manage.py runserver 127.0.0.1:8000"

pause
