import requests
import json
import logging
import time
from datetime import datetime, timedelta
import db_manager # Local module for SQLite operations

# --- Configuration Defaults ---
SYNC_INTERVAL_SECONDS = 60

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

    def _get_employee_info(self, device_id):
        params = {
            "filters": json.dumps([["attendance_device_id", "=", device_id]]),
            "fields": json.dumps(["name", "default_shift"])
        }
        try:
            res = requests.get(f"{self.frappe_url}/api/resource/Employee", headers=self.headers, params=params, timeout=self.timeout)
            if res.status_code == 200:
                data = res.json().get("data")
                return data[0] if data else None
        except Exception as e:
            logger.error(f"Error fetching employee info: {e}")
        return None

    def _get_shift_type_details(self, shift_type_name):
        """
        Fetches full document of Shift Type directly for accuracy.
        """
        try:
            # Use direct document fetch instead of filtered list
            res = requests.get(
                f"{self.frappe_url}/api/resource/Shift Type/{requests.utils.quote(shift_type_name)}", 
                headers=self.headers, 
                timeout=self.timeout
            )
            if res.status_code == 200:
                doc = res.json().get("data")
                if doc:
                    def parse_time(time_str):
                        if not time_str: return None
                        try: return datetime.strptime(time_str, '%H:%M:%S').time()
                        except:
                            try: return datetime.strptime(time_str, '%H:%M').time()
                            except: return None

                    # Use 60 minutes default as numeric tolerance fields are checkboxes in this version
                    DEFAULT_GRACE = 60 

                    return {
                        "name": shift_type_name,
                        "start_time": parse_time(doc.get("start_time")),
                        "end_time": parse_time(doc.get("end_time")),
                        "begin_check_in": doc.get("begin_check_in_before_shift_start", 0) or 0,
                        "allow_late": DEFAULT_GRACE, 
                        "allow_early": DEFAULT_GRACE,
                        "allow_checkout": doc.get("allow_check_out_after_shift_end", 0) or 0
                    }
            else:
                logger.error(f"Failed to fetch Shift Type {shift_type_name}. Status: {res.status_code}")
        except Exception as e:
            logger.error(f"Exception in _get_shift_type_details: {e}")
        return None

    def _get_latest_checkin(self, employee_name, checkin_date):
        params = {
            "filters": json.dumps([
                ["employee", "=", employee_name], 
                ["time", "like", f"{checkin_date.strftime('%Y-%m-%d')}%"]
            ]),
            "fields": json.dumps(["log_type"]),
            "order_by": "time desc", "limit_page_length": 1
        }
        try:
            res = requests.get(f"{self.frappe_url}/api/resource/Employee Checkin", headers=self.headers, params=params, timeout=self.timeout)
            if res.status_code == 200:
                data = res.json().get("data")
                return data[0] if data else None
        except: pass
        return None

    def send_checkin_to_frappe(self, record):
        uid, user_id, timestamp_str, status, verify_type, workcode, reserved = record
        dt = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S')
        
        emp_info = self._get_employee_info(user_id)
        if not emp_info: return None
        
        employee_name = emp_info.get("name")
        default_shift = emp_info.get("default_shift")
        shift = self._get_shift_type_details(default_shift) if default_shift else None
        latest = self._get_latest_checkin(employee_name, dt.date())
        
        last_log_type = latest.get("log_type") if latest else "None"
        determined_log_type = None
        e_in_str, l_in_str, e_out_str, l_out_str = "N/A", "N/A", "N/A", "N/A"

        # Check if we have valid start/end times
        has_valid_times = shift and shift.get("start_time") and shift.get("end_time")

        if has_valid_times:
            s_start = datetime.combine(dt.date(), shift["start_time"])
            s_end = datetime.combine(dt.date(), shift["end_time"])
            if s_end < s_start: s_end += timedelta(days=1)

            # Calculation of Windows
            win_e_in = s_start - timedelta(minutes=shift["begin_check_in"])
            win_l_in = s_start + timedelta(minutes=shift["allow_late"])
            win_e_out = s_end - timedelta(minutes=shift["allow_early"])
            win_l_out = s_end + timedelta(minutes=shift["allow_checkout"])
            
            e_in_str, l_in_str = win_e_in.strftime('%H:%M'), win_l_in.strftime('%H:%M')
            e_out_str, l_out_str = win_e_out.strftime('%H:%M'), win_l_out.strftime('%H:%M')

            if last_log_type == "None" or last_log_type == "OUT":
                if win_e_in <= dt <= win_l_in: determined_log_type = "IN"
                elif win_e_out <= dt <= win_l_out: determined_log_type = "OUT"
                else: determined_log_type = "IN" 
            else: # last was IN
                if win_e_out <= dt <= win_l_out or dt > win_l_in: determined_log_type = "OUT"
                else: determined_log_type = "IN"
        else:
            # Smart fallback for "Non Shift" or missing hours
            determined_log_type = "IN" if last_log_type == "None" else "OUT"

        # LOGGING
        logger.info("="*40)
        logger.info(f"Device ID       : {user_id}")
        logger.info(f"Employee Name   : {employee_name}")
        logger.info(f"Shift Type      : {default_shift if default_shift else 'NOT SET'}")
        logger.info(f"Working Time    : {shift['start_time'] if shift and shift['start_time'] else 'N/A'} - {shift['end_time'] if shift and shift['end_time'] else 'N/A'}")
        logger.info(f"Attendance Time : {timestamp_str}")
        logger.info(f"Log Type        : {determined_log_type}")
        logger.info(f"IN Window       : {e_in_str} to {l_in_str}")
        logger.info(f"OUT Window      : {e_out_str} to {l_out_str}")
        logger.info(f"Last Status     : {last_log_type}")
        logger.info("="*40)

        data = {
            "doctype": "Employee Checkin", "employee": employee_name,
            "time": dt.isoformat(), "log_type": determined_log_type, "device_id": user_id
        }

        if self._check_duplicate_checkin(employee_name, dt, user_id): return "DUPLICATE"

        try:
            res = requests.post(f"{self.frappe_url}/api/resource/Employee Checkin", headers=self.headers, data=json.dumps(data), timeout=self.timeout)
            if res.status_code == 200: return res.json().get("data", {}).get("name")
            self._log_response_error(res, "POST Employee Checkin")
        except Exception as e: logger.error(f"POST Error: {e}")
        return None

    def _get_employee_by_device_id(self, device_id):
        info = self._get_employee_info(device_id)
        return info.get("name") if info else None

    def _check_duplicate_checkin(self, employee_name, checkin_time, device_id):
        t1 = (checkin_time - timedelta(seconds=1)).isoformat()
        t2 = (checkin_time + timedelta(seconds=1)).isoformat()
        params = {"filters": json.dumps([["employee", "=", employee_name], ["time", "between", [t1, t2]], ["device_id", "=", device_id]]), "fields": json.dumps(["name"])}
        try:
            res = requests.get(f"{self.frappe_url}/api/resource/Employee Checkin", headers=self.headers, params=params, timeout=self.timeout)
            return len(res.json().get("data", [])) > 0
        except: return False

    def sync_attendance_to_frappe(self):
        recs = db_manager.get_unsynced_records()
        if not recs: return 0
        logger.info(f"Syncing {len(recs)} records...")
        count = 0
        for r in recs:
            res = self.send_checkin_to_frappe(r)
            if res:
                db_manager.mark_record_as_synced(r[0], r[1], r[2], res if res != "DUPLICATE" else "DUPLICATE")
                count += 1
        return count

    def run_syncer(self, sync_interval):
        logger.info("Frappe Sync Client started.")
        while True:
            try: self.sync_attendance_to_frappe()
            except Exception as e: logger.error(f"Loop Error: {e}")
            time.sleep(sync_interval)
