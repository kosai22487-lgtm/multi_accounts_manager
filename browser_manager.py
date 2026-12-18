import os
import subprocess
import platform
import shutil
import json

class BrowserManager:
    def __init__(self, config_file='config.json'):
        self.config = self._load_config(config_file)
        self.profiles_dir = self.config.get('profiles_dir', 'profiles')
        self._ensure_profiles_dir()
        self.running_processes = {}  # account_id -> subprocess

    def _load_config(self, config_file):
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {}

    def _ensure_profiles_dir(self):
        if not os.path.exists(self.profiles_dir):
            os.makedirs(self.profiles_dir)

    def get_chrome_path(self):
        system = platform.system().lower()
        
        if system == 'windows':
            paths = [
                self.config.get('chrome_paths', {}).get('windows', ''),
                self.config.get('chrome_paths', {}).get('windows_x86', ''),
                "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
                "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
            ]
            for path in paths:
                if path and os.path.exists(path):
                    return path
            return "chrome.exe"
        elif system == 'darwin':
            path = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
            return path if os.path.exists(path) else "google-chrome"
        else:
            for name in ['google-chrome', 'chromium', 'chromium-browser']:
                if shutil.which(name):
                    return name
            return "google-chrome"

    def get_profile_path(self, profile_name):
        return os.path.abspath(os.path.join(self.profiles_dir, profile_name))

    def create_profile(self, profile_name):
        profile_path = self.get_profile_path(profile_name)
        if not os.path.exists(profile_path):
            os.makedirs(profile_path, exist_ok=True)
        return profile_path

    def delete_profile(self, profile_name):
        profile_path = self.get_profile_path(profile_name)
        if os.path.exists(profile_path):
            try:
                shutil.rmtree(profile_path)
                return True
            except Exception:
                return False
        return False

    def launch_chrome(self, account_id, profile_name, url, proxy=None):
        """Launch Chrome with profile and optional proxy"""
        chrome_path = self.get_chrome_path()
        profile_path = self.get_profile_path(profile_name)
        self.create_profile(profile_name)
        
        cmd = [
            chrome_path,
            f"--user-data-dir={profile_path}",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-features=Translate",
            "--start-maximized",
        ]
        
        # Add proxy if provided
        if proxy:
            # Format: http://user:pass@ip:port or http://ip:port
            cmd.append(f"--proxy-server={proxy}")
        
        cmd.append(url)
        
        try:
            proc = subprocess.Popen(cmd)
            self.running_processes[account_id] = proc
            return True
        except Exception as e:
            print(f"Error launching Chrome: {e}")
            return False

    def is_running(self, account_id):
        proc = self.running_processes.get(account_id)
        if proc:
            return proc.poll() is None
        return False

    def close_account(self, account_id):
        proc = self.running_processes.get(account_id)
        if proc and proc.poll() is None:
            proc.terminate()
            return True
        return False

    def close_all(self):
        for account_id in list(self.running_processes.keys()):
            self.close_account(account_id)
        self.running_processes.clear()

    def list_profiles(self):
        if not os.path.exists(self.profiles_dir):
            return []
        return [d for d in os.listdir(self.profiles_dir) 
                if os.path.isdir(os.path.join(self.profiles_dir, d))]
