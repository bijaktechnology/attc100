import tkinter as tk
from tkinter import scrolledtext, messagebox, Checkbutton, BooleanVar
import threading
import queue
import logging
import os
import sys
import json
import subprocess
from datetime import datetime

# Import existing logic
import db_manager
import attendance_downloader
import frappe_sync_client
import updater

# Handle Windows Registry Import safely (for cross-platform dev)
try:
    import winreg
    HAS_WINREG = True
except ImportError:
    HAS_WINREG = False

CONFIG_FILE = 'config.json'

# --- DEVELOPER CONFIGURATION (HARDCODED FOR CLIENT SECURITY) ---
# Isi ini sebelum build EXE. Jangan biarkan kosong jika ingin fitur Auto-Update aktif.
DEVELOPER_GITHUB_REPO = "bijaktechnology/attc100"
DEVELOPER_GITHUB_TOKEN = "" # Isi dengan Personal Access Token (Read-Only)

class TextHandler(logging.Handler):
    """This class allows sending logs to a Tkinter Text widget."""
    def __init__(self, text_widget, log_queue):
        super().__init__()
        self.text_widget = text_widget
        self.log_queue = log_queue

    def emit(self, record):
        msg = self.format(record)
        self.log_queue.put(msg)

class AttendanceGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Attendance Sync Monitor by samkarsa.com")
        self.root.geometry("800x600")
        
        # Load Config first
        self.load_config()
        
        # Setup UI Elements
        self.setup_ui()
        
        # Setup Logging Queue
        self.log_queue = queue.Queue()
        
        # Setup Threads
        self.start_threads()
        
        # Start polling for logs
        self.root.after(100, self.poll_log_queue)

        # Check for Updates (in background)
        # Uses developer constants, not user config
        if DEVELOPER_GITHUB_REPO and DEVELOPER_GITHUB_TOKEN:
             # Inject developer credentials into config for the updater module to use
             # We modify the in-memory config object, but save_config() will strip these out
             self.config['GITHUB_REPO'] = DEVELOPER_GITHUB_REPO
             self.config['GITHUB_TOKEN'] = DEVELOPER_GITHUB_TOKEN
             threading.Thread(target=self.check_updates, daemon=True).start()

    def load_config(self):
        defaults = {
            "ZKTECO_IP": "192.168.40.81",
            "ZKTECO_PORT": 4370,
            "FRAPPE_URL": "https://erp-latihan.siumang.com",
            "FRAPPE_API_KEY": "",
            "FRAPPE_API_SECRET": "",
            "AUTO_START": False,
            "APP_VERSION": "1.0.0"
        }
        # Note: GITHUB_REPO and GITHUB_TOKEN are intentionally excluded from defaults/loading
        # so they don't get saved to the user's config.json
        
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, 'r') as f:
                    self.config = {**defaults, **json.load(f)}
            except:
                self.config = defaults
        else:
            self.config = defaults

    def save_config(self):
        # Create a copy to save, excluding sensitive developer keys if they somehow got in
        config_to_save = self.config.copy()
        if 'GITHUB_REPO' in config_to_save: del config_to_save['GITHUB_REPO']
        if 'GITHUB_TOKEN' in config_to_save: del config_to_save['GITHUB_TOKEN']

        try:
            with open(CONFIG_FILE, 'w') as f:
                json.dump(config_to_save, f, indent=4)
            return True
        except Exception as e:
            messagebox.showerror("Error", f"Failed to save config: {e}")
            return False

    def setup_ui(self):
        # Header
        header_frame = tk.Frame(self.root, pady=10)
        header_frame.pack(fill=tk.X)
        
        ver = self.config.get('APP_VERSION', '1.0.0')
        tk.Label(header_frame, text=f"Attendance C100 Sync Status (v{ver})", font=("Arial", 14, "bold")).pack()
        
        # Log Area
        self.log_area = scrolledtext.ScrolledText(self.root, state='disabled', height=20)
        self.log_area.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        self.log_area.tag_config('INFO', foreground='black')
        self.log_area.tag_config('WARNING', foreground='orange')
        self.log_area.tag_config('ERROR', foreground='red')

        # Buttons
        btn_frame = tk.Frame(self.root, pady=10)
        btn_frame.pack(fill=tk.X)
        
        tk.Button(btn_frame, text="Settings", command=self.open_settings_window).pack(side=tk.LEFT, padx=10)
        
        # Update check button is still available
        tk.Button(btn_frame, text="Check Updates", command=lambda: threading.Thread(target=self.check_updates, daemon=True).start()).pack(side=tk.LEFT, padx=5)
        
        tk.Button(btn_frame, text="Open Log File", command=self.open_log_file).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Clear Screen", command=self.clear_screen).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Exit", command=self.on_closing).pack(side=tk.RIGHT, padx=10)

    def open_settings_window(self):
        settings_win = tk.Toplevel(self.root)
        settings_win.title("Configuration Settings")
        settings_win.geometry("500x450")
        
        entries = {}

        # Helper to create label + entry
        def create_entry(label_text, key, show=None):
            frame = tk.Frame(settings_win, pady=5)
            frame.pack(fill=tk.X, padx=10)
            tk.Label(frame, text=label_text, width=20, anchor='w').pack(side=tk.LEFT)
            entry = tk.Entry(frame, show=show)
            entry.insert(0, str(self.config.get(key, "")))
            entry.pack(side=tk.RIGHT, expand=True, fill=tk.X)
            entries[key] = entry
            return entry

        tk.Label(settings_win, text="ZKTeco Device Config", font=("Arial", 10, "bold")).pack(pady=10)
        create_entry("Device IP:", "ZKTECO_IP")
        create_entry("Device Port:", "ZKTECO_PORT")

        tk.Label(settings_win, text="Frappe API Config", font=("Arial", 10, "bold")).pack(pady=10)
        create_entry("Frappe URL:", "FRAPPE_URL")
        create_entry("API Key:", "FRAPPE_API_KEY")
        create_entry("API Secret:", "FRAPPE_API_SECRET", show="*")

        # Checkbox for Auto Start
        auto_start_var = BooleanVar(value=self.config.get("AUTO_START", False))
        
        def toggle_registry():
            if not HAS_WINREG:
                messagebox.showwarning("Not Supported", "Auto-start is only supported on Windows.")
                return

            try:
                key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0, winreg.KEY_ALL_ACCESS)
                app_name = "AttendanceSync"
                
                if auto_start_var.get():
                    # Check if running as compiled exe or script
                    if getattr(sys, 'frozen', False):
                        exe_path = sys.executable
                    else:
                        exe_path = sys.executable 

                    winreg.SetValueEx(key, app_name, 0, winreg.REG_SZ, exe_path)
                    logging.info("Registry: Auto-start ENABLED.")
                else:
                    try:
                        winreg.DeleteValue(key, app_name)
                        logging.info("Registry: Auto-start DISABLED.")
                    except FileNotFoundError:
                        pass # Key didn't exist
                
                winreg.CloseKey(key)
            except Exception as e:
                messagebox.showerror("Registry Error", str(e))
                # Revert checkbox if failed
                auto_start_var.set(not auto_start_var.get())

        tk.Checkbutton(settings_win, text="Run Automatically on Windows Startup", variable=auto_start_var, command=toggle_registry).pack(pady=20)

        def save_and_close():
            # Update config dict
            for key, entry in entries.items():
                val = entry.get()
                if key == "ZKTECO_PORT":
                    try: val = int(val)
                    except: val = 4370
                self.config[key] = val
            
            self.config["AUTO_START"] = auto_start_var.get()
            
            if self.save_config():
                messagebox.showinfo("Success", "Configuration saved! Please restart the application to apply changes.")
                settings_win.destroy()

        tk.Button(settings_win, text="Save Configuration", command=save_and_close, bg="#dddddd").pack(pady=10)


    def start_threads(self):
        # Initialize DB
        db_manager.init_db()
        
        # Configure logging
        logger = logging.getLogger()
        logger.setLevel(logging.INFO)
        formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
        
        # Clear existing handlers to avoid duplicates on restart
        if logger.hasHandlers():
            logger.handlers.clear()

        handler = TextHandler(self.log_area, self.log_queue)
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
        file_handler = logging.FileHandler("attendance_sync.log")
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

        # Start Downloader Thread
        self.downloader_thread = threading.Thread(
            target=self.run_downloader, daemon=True, name="Downloader"
        )
        self.downloader_thread.start()

        # Start Syncer Thread
        self.syncer_thread = threading.Thread(
            target=self.run_syncer, daemon=True, name="Syncer"
        )
        self.syncer_thread.start()

    def run_downloader(self):
        downloader = attendance_downloader.AttendanceDownloader(self.config['ZKTECO_IP'], self.config['ZKTECO_PORT'])
        downloader.run_downloader()

    def run_syncer(self):
        syncer = frappe_sync_client.FrappeSyncClient(self.config['FRAPPE_URL'], self.config['FRAPPE_API_KEY'], self.config['FRAPPE_API_SECRET'])
        syncer.run_syncer()

    def check_updates(self):
        app_updater = updater.AppUpdater(self.config)
        has_update, new_version, asset_url = app_updater.check_for_update()
        
        if has_update:
            msg = f"New version {new_version} found! Do you want to download and install it now?"
            if messagebox.askyesno("Update Available", msg):
                logging.info("Starting update process...")
                success = app_updater.perform_update(asset_url, new_version)
                if not success:
                     logging.error("Update failed. Check logs.")
        else:
             logging.info("You are using the latest version.")

    def poll_log_queue(self):
        try:
            while True:
                msg = self.log_queue.get_nowait()
                self.log_area.configure(state='normal')
                self.log_area.insert(tk.END, msg + '\n')
                self.log_area.see(tk.END)
                self.log_area.configure(state='disabled')
        except queue.Empty:
            pass
        
        self.root.after(100, self.poll_log_queue)

    def open_log_file(self):
        log_file = "attendance_sync.log"
        if os.path.exists(log_file):
            if sys.platform == "win32":
                os.startfile(log_file)
            else:
                subprocess.call(["open", log_file])

    def clear_screen(self):
        self.log_area.configure(state='normal')
        self.log_area.delete(1.0, tk.END)
        self.log_area.configure(state='disabled')

    def on_closing(self):
        self.root.destroy()
        sys.exit(0)

if __name__ == "__main__":
    root = tk.Tk()
    app = AttendanceGUI(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()
