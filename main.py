import threading
import time
import db_manager
import attendance_downloader
import frappe_sync_client
import logging
import os
import json
import sys

# Ensure the script directory is in sys.path
script_dir = os.path.dirname(os.path.abspath(__file__))
if script_dir not in sys.path:
    sys.path.insert(0, script_dir)

CONFIG_FILE = 'config.json'

def load_config():
    defaults = {
        "ZKTECO_IP": "192.168.40.81",
        "ZKTECO_PORT": 4370,
        "FRAPPE_URL": "https://erp-latihan.siumang.com",
        "FRAPPE_API_KEY": "f0d8f6b5079f19b",
        "FRAPPE_API_SECRET": "2465b9ce448a10f",
        "SYNC_INTERVAL_SECONDS": 60 # Added default here for consistency
    }
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r') as f:
                return {**defaults, **json.load(f)}
        except:
            pass
    return defaults

config = load_config()

# --- Configuration ---
ZKTECO_IP = config['ZKTECO_IP']
ZKTECO_PORT = config['ZKTECO_PORT']

FRAPPE_URL = config['FRAPPE_URL']
FRAPPE_API_KEY = config['FRAPPE_API_KEY']
FRAPPE_API_SECRET = config['FRAPPE_API_SECRET']
SYNC_INTERVAL_SECONDS = config['SYNC_INTERVAL_SECONDS'] # Get from config

# --- Logging Setup ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(threadName)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("attendance_sync.log"),
        logging.StreamHandler()
    ],
    force=True
)
logger = logging.getLogger(__name__)

def run_downloader_thread(ip, port):
    downloader = attendance_downloader.AttendanceDownloader(ip, port)
    downloader.run_downloader()

def run_syncer_thread(frappe_url, api_key, api_secret, sync_interval): # Added sync_interval
    syncer = frappe_sync_client.FrappeSyncClient(frappe_url, api_key, api_secret)
    syncer.run_syncer(sync_interval) # Pass sync_interval

if __name__ == '__main__':
    logger.info("Starting Attendance C100 Sync Application...")

    # Initialize the database
    db_manager.init_db()
    logger.info("Local SQLite database initialized.")

    # Create and start the downloader thread
    downloader_thread = threading.Thread(
        target=run_downloader_thread,
        args=(ZKTECO_IP, ZKTECO_PORT),
        name="DownloaderThread"
    )
    downloader_thread.daemon = True # Allow main program to exit even if this thread is still running
    downloader_thread.start()
    logger.info(f"Attendance Downloader Thread started (IP: {ZKTECO_IP}, Port: {ZKTECO_PORT}).")

    # Create and start the syncer thread
    syncer_thread = threading.Thread(
        target=run_syncer_thread,
        args=(FRAPPE_URL, FRAPPE_API_KEY, FRAPPE_API_SECRET, SYNC_INTERVAL_SECONDS), # Added SYNC_INTERVAL_SECONDS
        name="SyncerThread"
    )
    syncer_thread.daemon = True # Allow main program to exit even if this thread is still running
    syncer_thread.start()
    logger.info(f"Frappe Sync Client Thread started (Frappe URL: {FRAPPE_URL}, Sync Interval: {SYNC_INTERVAL_SECONDS}s).") # Updated log message

    try:
        # Keep the main thread alive, or join the daemon threads if needed for proper shutdown
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Application stopped by user (KeyboardInterrupt).")
        # In a real-world scenario, you might want to gracefully stop threads here
        # For daemon threads, simply exiting main thread will terminate them.
    except Exception as e:
        logger.error(f"An unhandled error occurred in the main thread: {e}")
