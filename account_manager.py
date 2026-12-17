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
                    return json.load(f)
            except Exception:
                return {"next_id": 1, "accounts": []}
        return {"next_id": 1, "accounts": []}

    def _save(self):
        with open(self.accounts_file, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, indent=2, ensure_ascii=False)

    def add_account(self, name, phone, platform):
        account = {
            "id": self.data["next_id"],
            "name": name,
            "phone": phone,
            "platform": platform,
            "profile_name": f"profile_{platform}_{self.data['next_id']}",
            "status": "offline",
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

    def count(self):
        return len(self.data["accounts"])
