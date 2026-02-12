@echo off
echo Memulai proses build Attendance Sync ke EXE...
pip install -r requirements.txt
pyinstaller --noconfirm --onefile --windowed --name "AttendanceSync" --icon="generate_icon.py" --add-data "config.json;." monitor_gui.py
echo Build selesai! File EXE ada di folder dist.
pause
