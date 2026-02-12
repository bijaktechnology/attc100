import threading
import time
import logging
import os
import sys
import json
import subprocess
from pystray import Icon, Menu, MenuItem
from PIL import Image

# Ensure the script directory is in sys.path
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)

# --- Logging Setup ---
log_file = "attendance_sync.log"
log_format = '%(asctime)s - %(levelname)s - %(message)s'
root_logger = logging.getLogger()
root_logger.setLevel(logging.INFO)

for handler in root_logger.handlers[:]:
    root_logger.removeHandler(handler)

file_handler = logging.FileHandler(log_file)
file_handler.setFormatter(logging.Formatter(log_format))
root_logger.addHandler(file_handler)

stream_handler = logging.StreamHandler(sys.stdout)
stream_handler.setFormatter(logging.Formatter(log_format))
root_logger.addHandler(stream_handler)

import db_manager
import attendance_downloader
import frappe_sync_client

CONFIG_FILE = 'config.json'

def load_config():
    defaults = {
        "ZKTECO_IP": "192.168.40.81",
        "ZKTECO_PORT": 4370,
        "FRAPPE_URL": "https://erp-latihan.siumang.com",
        "FRAPPE_API_KEY": "f0d8f6b5079f19b",
        "FRAPPE_API_SECRET": "2465b9ce448a10f",
        "POLLING_INTERVAL_SECONDS": 30,
        "SYNC_INTERVAL_SECONDS": 60
    }
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                config = json.load(f)
                return {**defaults, **config}
        except: pass
    return defaults

logger = logging.getLogger("MainTray")

class AttendanceTrayApp:
    def __init__(self):
        self.icon = None
        self.stop_event = threading.Event()
        self.app_name = "Attendance Sync by samkarsa.com"
        self.config = load_config()
        self.device_connected = False
        self.current_icon_color = None # 'blue' or 'yellow'
        
        # Load Icons
        self.icons = {}
        self.ensure_icons()
        self.load_images()

    def ensure_icons(self):
        if not os.path.exists('icon_blue.png') or not os.path.exists('icon_yellow.png'):
            try:
                from generate_icon import create_icons
                create_icons()
            except Exception as e:
                logger.error(f"Failed to generate icons: {e}")

    def load_images(self):
        try:
            self.icons['blue'] = Image.open("icon_blue.png")
            self.icons['yellow'] = Image.open("icon_yellow.png")
        except:
            # Fallback if images missing
            fallback = Image.new('RGB', (64, 64), color='blue')
            self.icons['blue'] = fallback
            self.icons['yellow'] = fallback

    def update_tray_icon(self):
        """Changes the tray icon based on connection status."""
        new_color = 'yellow' if self.device_connected else 'blue'
        if self.icon and self.current_icon_color != new_color:
            self.icon.icon = self.icons[new_color]
            self.current_icon_color = new_color

    def get_status_text(self, item):
        status = "Connected" if self.device_connected else "Disconnected"
        return f"Fingerprint: {status}"

    def show_console(self, icon, item):
        if sys.platform == "win32":
            cmd = f'start "{self.app_name} Console" cmd /K "echo Monitoring logs for {self.app_name}... & echo. & powershell -Command Get-Content {log_file} -Wait -Tail 30"'
            subprocess.Popen(cmd, shell=True)

    def open_log(self, icon, item):
        if os.path.exists(log_file): os.startfile(log_file)

    def open_config(self, icon, item):
        if os.path.exists(CONFIG_FILE): os.startfile(CONFIG_FILE)

    def quit_app(self, icon, item):
        logger.info(f"Stopping {self.app_name}...")
        self.stop_event.set()
        if self.icon: self.icon.stop()
        os._exit(0)

    def setup_tray(self):
        self.current_icon_color = 'blue'
        menu = Menu(
            MenuItem(self.app_name, lambda: None, enabled=False),
            MenuItem(self.get_status_text, lambda: None, enabled=False),
            Menu.SEPARATOR,
            MenuItem('Show Console (Real-time)', self.show_console),
            MenuItem('Open Log File', self.open_log),
            MenuItem('Settings / Config', self.open_config),
            Menu.SEPARATOR,
            MenuItem('Exit', self.quit_app)
        )
        self.icon = Icon("AttendanceSync", self.icons['blue'], self.app_name, menu)

    def run_downloader(self):
        downloader = attendance_downloader.AttendanceDownloader(
            self.config['ZKTECO_IP'], self.config['ZKTECO_PORT']
        )
        while not self.stop_event.is_set():
            downloader.fetch_new_attendance()
            
            # Update connection status
            self.device_connected = downloader.zk.is_connect if downloader.zk else False
            
            # Change Icon Color
            self.update_tray_icon()
            
            status_str = "CONNECTED" if self.device_connected else "DISCONNECTED"
            logger.info(f"Fingerprint Status Check: {status_str} (IP: {self.config['ZKTECO_IP']})")
            
            interval = self.config.get('POLLING_INTERVAL_SECONDS', 30)
            for _ in range(interval): 
                if self.stop_event.is_set(): break
                time.sleep(1)

    def run_syncer(self):
        syncer = frappe_sync_client.FrappeSyncClient(
            self.config['FRAPPE_URL'], self.config['FRAPPE_API_KEY'], self.config['FRAPPE_API_SECRET']
        )
        syncer.run_syncer()

    def run(self):
        logger.info(f"Starting {self.app_name}...")
        db_manager.init_db()
        threading.Thread(target=self.run_downloader, daemon=True, name="Downloader").start()
        threading.Thread(target=self.run_syncer, daemon=True, name="Syncer").start()
        self.setup_tray()
        self.icon.run()

if __name__ == "__main__":
    app = AttendanceTrayApp()
    app.run()