import requests
import os
import sys
import shutil
import logging
import json
import subprocess
import time
from packaging import version

logger = logging.getLogger(__name__)

# URL Constants for GitHub API
# GET https://api.github.com/repos/{owner}/{repo}/releases/latest
# Header: Authorization: token {token}

class AppUpdater:
    def __init__(self, config):
        self.config = config
        self.repo = config.get("GITHUB_REPO", "") # Format: user/repo
        self.token = config.get("GITHUB_TOKEN", "")
        self.current_version = config.get("APP_VERSION", "0.0.0")
        self.is_running_frozen = getattr(sys, 'frozen', False)

    def check_for_update(self):
        """
        Check GitHub Releases for a newer version.
        Returns (has_update, new_version, asset_url)
        """
        if not self.repo or not self.token:
            logger.warning("GitHub Repo or Token not configured. Update check skipped.")
            return False, None, None

        url = f"https://api.github.com/repos/{self.repo}/releases/latest"
        headers = {
            "Authorization": f"token {self.token}",
            "Accept": "application/vnd.github.v3+json"
        }

        try:
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code == 200:
                release_data = response.json()
                tag_name = release_data.get("tag_name", "0.0.0").lstrip("v")
                
                # Use packaging.version to compare versions properly
                if version.parse(tag_name) > version.parse(self.current_version):
                    logger.info(f"New version found: {tag_name} (Current: {self.current_version})")
                    
                    # Find the asset (exe or zip)
                    assets = release_data.get("assets", [])
                    download_url = None
                    for asset in assets:
                        # Assuming the release asset is named AttendanceSync.exe or similar
                        if asset['name'].endswith(".exe"):
                            download_url = asset['url'] # API URL for asset
                            break
                    
                    if download_url:
                        return True, tag_name, download_url
                    else:
                        logger.warning("New release found but no .exe asset attached.")
            elif response.status_code == 404:
                logger.warning("Repository or Release not found (Check Repo name/Token).")
            else:
                logger.error(f"GitHub API Error: {response.status_code} - {response.text}")

        except Exception as e:
            logger.error(f"Error checking for updates: {e}")
        
        return False, None, None

    def perform_update(self, download_url, new_version):
        """
        Download the new executable and prepare to restart.
        """
        logger.info(f"Downloading update {new_version}...")
        
        headers = {
            "Authorization": f"token {self.token}",
            "Accept": "application/octet-stream" # Required to download binary from API
        }

        try:
            # Determine temp filename
            temp_exe = "AttendanceSync_new.exe"
            
            with requests.get(download_url, headers=headers, stream=True, timeout=60) as r:
                r.raise_for_status()
                with open(temp_exe, 'wb') as f:
                    for chunk in r.iter_content(chunk_size=8192):
                        f.write(chunk)
            
            logger.info("Download complete. Applying update...")
            
            # Create a batch script to replace the current exe and restart
            # This is necessary because Windows locks the running .exe
            if self.is_running_frozen:
                current_exe = sys.executable
            else:
                # Dev mode: just log
                logger.info("Running in dev mode. Update downloaded to AttendanceSync_new.exe but not applied.")
                return True

            batch_script = f"""
            @echo off
            timeout /t 3 /nobreak
            move /y "{temp_exe}" "{current_exe}"
            start "" "{current_exe}"
            del "%~f0"
            """
            
            with open("update_apply.bat", "w") as bat:
                bat.write(batch_script)

            logger.info("Restarting application to apply update...")
            subprocess.Popen("update_apply.bat", shell=True)
            sys.exit(0) # Close current app

        except Exception as e:
            logger.error(f"Failed to perform update: {e}")
            return False

if __name__ == "__main__":
    # Test only
    cfg = {"GITHUB_REPO": "user/repo", "GITHUB_TOKEN": "token", "APP_VERSION": "1.0.0"}
    updater = AppUpdater(cfg)
    print("Updater module ready.")
