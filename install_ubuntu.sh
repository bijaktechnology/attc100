#!/bin/bash

echo "Memulai instalasi Attendance Sync sebagai Service..."

# Install python3-pip dan venv
sudo apt update
sudo apt install -y python3-pip python3-venv

# Buat virtual environment
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Buat file service
CAT_SERVICE <<EOF | sudo tee /etc/systemd/system/attendance-sync.service
[Unit]
Description=Attendance Sync Service C100
After=network.target

[Service]
User=$USER
WorkingDirectory=$(pwd)
ExecStart=$(pwd)/venv/bin/python main.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF

# Reload dan jalankan service
sudo systemctl daemon-reload
sudo systemctl enable attendance-sync
sudo systemctl start attendance-sync

echo "Instalasi selesai! Gunakan 'sudo systemctl status attendance-sync' untuk mengecek."
