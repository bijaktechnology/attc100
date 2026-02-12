import time
import logging
from datetime import datetime, timedelta
from zk import ZK
import db_manager # Local module for SQLite operations

# --- Configuration ---
ZKTECO_IP = '192.168.40.81'  # Replace with your device's IP Address
ZKTECO_PORT = 4370          # Default ZKTeco port
POLLING_INTERVAL_SECONDS = 30 # How often to poll the device for new data
LAST_ACTIVITY_CHECK_INTERVAL_SECONDS = 60 # How often to check last activity to avoid constant connection/disconnection

# --- Logging Setup ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AttendanceDownloader:
    def __init__(self, ip, port):
        self.ip = ip
        self.port = port
        self.zk = None
        self.last_fetched_record_time = None # To keep track of the last record fetched
        self.last_activity_time = datetime.now() # To manage connection

    def connect_device(self):
        if self.zk and self.zk.is_connect:
            return True
        try:
            self.zk = ZK(self.ip, self.port)
            self.zk.connect()
            logger.info(f"Successfully connected to ZKTeco device at {self.ip}:{self.port}")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to ZKTeco device at {self.ip}:{self.port}: {e}")
            self.zk = None
            return False

    def disconnect_device(self):
        if self.zk and self.zk.is_connect:
            try:
                self.zk.disconnect()
                logger.info("Disconnected from ZKTeco device.")
            except Exception as e:
                logger.error(f"Error disconnecting from ZKTeco device: {e}")
            finally:
                self.zk = None

    def fetch_new_attendance(self):
        if not self.connect_device():
            return

        try:
            # Check last activity to potentially avoid fetching old records or re-processing
            # Note: pyzk's get_attendance fetches ALL records. Filtering must be done locally.
            attendances = self.zk.get_attendance()
            logger.info(f"Fetched {len(attendances)} raw attendance records.")

            new_records_count = 0
            for att in attendances:
                # Filter out records older than our last fetched time, if set
                if self.last_fetched_record_time and att.timestamp <= self.last_fetched_record_time:
                    continue

                # pyzk's att.timestamp is already a datetime object
                if db_manager.insert_attendance_record(
                    att.uid,
                    att.user_id,
                    att.timestamp.strftime('%Y-%m-%d %H:%M:%S'), # Store as string for SQLite DATETIME
                    att.status,
                    getattr(att, 'verify_type', 0),
                    getattr(att, 'workcode', 0),
                    getattr(att, 'reserved', '')
                ):
                    new_records_count += 1
                    # Update last_fetched_record_time if this is newer
                    if not self.last_fetched_record_time or att.timestamp > self.last_fetched_record_time:
                        self.last_fetched_record_time = att.timestamp

            if new_records_count > 0:
                logger.info(f"Inserted {new_records_count} new attendance records into local DB.")
            else:
                logger.info("No new attendance records to insert into local DB.")

        except Exception as e:
            logger.error(f"Error fetching attendance data: {e}")
        finally:
            # Disconnect if connection was made just for this fetch, or if it's been idle
            if (datetime.now() - self.last_activity_time).total_seconds() > LAST_ACTIVITY_CHECK_INTERVAL_SECONDS:
                self.disconnect_device()
                self.last_activity_time = datetime.now()


    def run_downloader(self):
        logger.info("Attendance Downloader started.")
        # Initialize DB on start
        db_manager.init_db()

        while True:
            self.fetch_new_attendance()
            time.sleep(POLLING_INTERVAL_SECONDS)

if __name__ == '__main__':
    # For testing, ensure DB is initialized
    db_manager.init_db()
    downloader = AttendanceDownloader(ZKTECO_IP, ZKTECO_PORT)
    downloader.run_downloader()
