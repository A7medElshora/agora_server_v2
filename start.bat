@echo off
echo Starting Agora Server in F:\flutter\apps\agora_server_v2...

cd /d F:\flutter\apps\agora_server_v2

pip install -r requirements.txt

python app.py

pause