import json
import os
from datetime import datetime

class AccountManager:
    def __init__(self, accounts_file='accounts.json'):
        self.accounts_file = accounts_file
        self.data = self._load()

    def _load(self):
        if os.path.exists(self.accounts_file):
            try:
                with open(self.accounts_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    # Ensure groups key exists (backward compatibility)
                    if 'groups' not in data:
                        data['groups'] = []
                    return data
            except Exception:
                return {"next_id": 1, "accounts": [], "groups": []}
        return {"next_id": 1, "accounts": [], "groups": []}

    def _save(self):
        with open(self.accounts_file, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)

    # ========== ACCOUNT METHODS ==========
    def add_account(self, name, phone, platform, group_id=None, proxy=''):
        account = {
            "id": self.data["next_id"],
            "name": name,
            "phone": phone,
            "platform": platform,
            "profile_name": f"profile_{platform}_{self.data['next_id']}",
            "status": "offline",
            "group_id": group_id,
            "proxy": proxy,
            "retry_count": 0,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        self.data["accounts"].append(account)
        self.data["next_id"] += 1
        self._save()
        return account

    def remove_account(self, account_id):
        self.data["accounts"] = [
            a for a in self.data["accounts"] if a["id"] != account_id
        ]
        self._save()

    def update_account(self, account_id, **kwargs):
        for account in self.data["accounts"]:
            if account["id"] == account_id:
                account.update(kwargs)
                self._save()
                return account
        return None

    def get_all(self):
        return self.data["accounts"]

    def get_by_id(self, account_id):
        for account in self.data["accounts"]:
            if account["id"] == account_id:
                return account
        return None

    def get_by_group(self, group_id):
        if group_id is None:
            return self.data["accounts"]
        return [a for a in self.data["accounts"] if a.get("group_id") == group_id]

    def count(self):
        return len(self.data["accounts"])

    def increment_retry(self, account_id):
        for account in self.data["accounts"]:
            if account["id"] == account_id:
                account["retry_count"] = account.get("retry_count", 0) + 1
                self._save()
                return account["retry_count"]
        return 0

    def reset_retry(self, account_id):
        for account in self.data["accounts"]:
            if account["id"] == account_id:
                account["retry_count"] = 0
                self._save()
                return True
        return False

    # ========== GROUP METHODS ==========
    def add_group(self, name):
        group = {
            "id": len(self.data["groups"]) + 1,
            "name": name,
            "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        self.data["groups"].append(group)
        self._save()
        return group

    def remove_group(self, group_id):
        self.data["groups"] = [
            g for g in self.data["groups"] if g["id"] != group_id
        ]
        # Unassign accounts from deleted group
        for acc in self.data["accounts"]:
            if acc.get("group_id") == group_id:
                acc["group_id"] = None
        self._save()

    def get_groups(self):
        return self.data["groups"]

    def get_group_by_id(self, group_id):
        for g in self.data["groups"]:
            if g["id"] == group_id:
                return g
        return None

    # ========== BACKUP / RESTORE ==========
    def export_data(self, filepath):
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
            return True
        except Exception:
            return False

    def import_data(self, filepath):
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if 'accounts' in data:
                    if 'groups' not in data:
                        data['groups'] = []
                    self.data = data
                    self._save()
                    return True
            return False
        except Exception:
            return False
