import requests
import json
import logging
import time
from datetime import datetime, timedelta
import db_manager # Local module for SQLite operations

# --- Configuration ---
FRAPPE_URL = 'http://localhost:8000' # Replace with your Frappe URL
API_KEY = 'your_api_key'             # Replace with your Frappe API Key
API_SECRET = 'your_api_secret'       # Replace with your Frappe API Secret
SYNC_INTERVAL_SECONDS = 60          # How often to try syncing data to Frappe

# --- Logging Setup ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class FrappeSyncClient:
    def __init__(self, frappe_url, api_key, api_secret):
        self.frappe_url = frappe_url.strip().rstrip('/')
        self.api_key = api_key.strip()
        self.api_secret = api_secret.strip()
        self.headers = {
            "Authorization": f"token {self.api_key}:{self.api_secret}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        self.timeout = 30 # Seconds

    def _log_response_error(self, response, context):
        try:
            error_data = response.json()
            server_messages = error_data.get("_server_messages", "")
            logger.error(f"Frappe Error during {context}: {response.status_code} - {server_messages or response.text}")
        except:
            logger.error(f"Frappe Error during {context}: {response.status_code} - {response.text}")

    def send_checkin_to_frappe(self, record):
        """
        Sends a single attendance record to Frappe's Employee Checkin DocType.
        Record is expected as: (uid, user_id, timestamp, status, verify_type, workcode, reserved)
        """
        uid, user_id, timestamp_str, status, verify_type, workcode, reserved = record

        # Convert timestamp string back to datetime for Frappe's expected format
        checkin_time = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S')

        # Frappe expects log_type as 'IN' or 'OUT'
        log_type = "IN" if status == 0 else "OUT" 

        # First, find the employee in Frappe based on attendance_device_id
        employee_name = self._get_employee_by_device_id(user_id)
        if not employee_name:
            logger.warning(f"Employee with attendance_device_id {user_id} not found in Frappe (or API Error). Skipping checkin for {user_id} at {timestamp_str}.")
            return None 

        data = {
            "doctype": "Employee Checkin",
            "employee": employee_name,
            "time": checkin_time.isoformat(),
            "log_type": log_type,
            "device_id": user_id
        }

        # Check if a similar Employee Checkin already exists in Frappe to prevent duplicates
        if self._check_duplicate_checkin(employee_name, checkin_time, user_id):
            logger.info(f"Duplicate checkin found in Frappe for {employee_name} at {checkin_time}. Marking as synced locally.")
            return "DUPLICATE"

        try:
            response = requests.post(
                f"{self.frappe_url}/api/resource/Employee Checkin", 
                headers=self.headers, 
                data=json.dumps(data),
                timeout=self.timeout
            )
            if response.status_code != 200:
                self._log_response_error(response, "POST Employee Checkin")
                return None

            response_json = response.json()
            frappe_docname = response_json.get("data", {}).get("name")
            logger.info(f"Successfully sent checkin for {user_id} at {timestamp_str} to Frappe. Frappe DocName: {frappe_docname}")
            return frappe_docname

        except requests.exceptions.RequestException as e:
            logger.error(f"Connection Error during POST: {e}")
        return None

    def _get_employee_by_device_id(self, device_id):
        """
        Helper to find Frappe Employee 'name' by 'attendance_device_id'.
        """
        params = {
            "filters": json.dumps([["attendance_device_id", "=", device_id]]),
            "fields": json.dumps(["name"])
        }
        try:
            response = requests.get(
                f"{self.frappe_url}/api/resource/Employee", 
                headers=self.headers, 
                params=params,
                timeout=self.timeout
            )
            if response.status_code != 200:
                self._log_response_error(response, f"GET Employee ({device_id})")
                return None
            
            data = response.json().get("data")
            if data and len(data) > 0:
                return data[0].get("name")
            return None
        except requests.exceptions.RequestException as e:
            logger.error(f"Request Exception fetching employee {device_id}: {e}")
            return None

    def _check_duplicate_checkin(self, employee_name, checkin_time, device_id):
        """
        Checks if a similar Employee Checkin record already exists in Frappe
        """
        time_minus_one_sec = (checkin_time - timedelta(seconds=1)).isoformat()
        time_plus_one_sec = (checkin_time + timedelta(seconds=1)).isoformat()

        params = {
            "filters": json.dumps([
                ["employee", "=", employee_name],
                ["time", "between", [time_minus_one_sec, time_plus_one_sec]],
                ["device_id", "=", device_id]
            ]),
            "fields": json.dumps(["name"])
        }

        try:
            response = requests.get(
                f"{self.frappe_url}/api/resource/Employee Checkin", 
                headers=self.headers, 
                params=params,
                timeout=self.timeout
            )
            if response.status_code == 200:
                data = response.json().get("data")
                return data and len(data) > 0
            return False
        except requests.exceptions.RequestException as e:
            logger.error(f"Error checking for duplicate checkin: {e}")
            return False

    def run_syncer(self):
        logger.info("Frappe Sync Client started.")
        while True:
            unsynced_records = db_manager.get_unsynced_records()
            if unsynced_records:
                logger.info(f"Found {len(unsynced_records)} unsynced records to send to Frappe.")
                for record in unsynced_records:
                    uid, user_id, timestamp_str, status, verify_type, workcode, reserved = record
                    frappe_docname = self.send_checkin_to_frappe(record)
                    if frappe_docname:
                        # Only mark as synced if successfully sent OR identified as duplicate
                        if frappe_docname == "DUPLICATE":
                             db_manager.mark_record_as_synced(uid, user_id, timestamp_str, "DUPLICATE_IN_FRAPPE")
                        else:
                            db_manager.mark_record_as_synced(uid, user_id, timestamp_str, frappe_docname)
                        logger.debug(f"Record {uid}-{user_id}-{timestamp_str} marked as synced locally.")
                    else:
                        logger.warning(f"Failed to sync record {uid}-{user_id}-{timestamp_str} to Frappe. Will retry.")
            else:
                logger.info("No unsynced records found. Waiting...")

            time.sleep(SYNC_INTERVAL_SECONDS)

if __name__ == '__main__':
    # Ensure DB is initialized
    db_manager.init_db()
    
    # Example usage:
    # Set your actual Frappe URL, API Key, and API Secret
    # client = FrappeSyncClient(FRAPPE_URL, API_KEY, API_SECRET)
    # client.run_syncer()
    
    logger.info("Frappe Sync Client can be run by instantiating and calling .run_syncer()")
    logger.info("Remember to set FRAPPE_URL, API_KEY, and API_SECRET in the script.")
