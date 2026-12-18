import sys
import os
import json
import shutil
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QListWidget, QListWidgetItem, QPushButton, QLabel, QLineEdit,
    QDialog, QMessageBox, QComboBox, QFileDialog
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor

from account_manager import AccountManager
from browser_manager import BrowserManager


class AddAccountDialog(QDialog):
    def __init__(self, config, groups, parent=None):
        super().__init__(parent)
        self.config = config
        self.groups = groups
        self.result_data = None
        self._setup_ui()

    def _setup_ui(self):
        self.setWindowTitle("Add Account")
        self.setFixedSize(420, 420)
        self.setStyleSheet("""
            QDialog { background-color: #0f172a; }
            QLabel { color: #e2e8f0; font-size: 12px; }
            QLineEdit, QComboBox {
                background-color: #1e293b;
                color: #e2e8f0;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 8px;
                font-size: 12px;
            }
            QPushButton {
                background-color: #14b8a6;
                color: white;
                border-radius: 6px;
                padding: 10px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover { background-color: #0d9488; }
        """)

        layout = QVBoxLayout()
        layout.setSpacing(10)

        layout.addWidget(QLabel("Platform:"))
        self.platform_combo = QComboBox()
        for pid, pinfo in self.config.get('platforms', {}).items():
            self.platform_combo.addItem(pinfo['name'], pid)
        layout.addWidget(self.platform_combo)

        layout.addWidget(QLabel("Account Name:"))
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("e.g., T1 or W1")
        layout.addWidget(self.name_input)

        layout.addWidget(QLabel("Phone Number:"))
        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("+95 9xxx xxx xxx")
        layout.addWidget(self.phone_input)

        layout.addWidget(QLabel("Proxy (Optional):"))
        self.proxy_input = QLineEdit()
        self.proxy_input.setPlaceholderText("http://user:pass@ip:port")
        layout.addWidget(self.proxy_input)

        layout.addWidget(QLabel("Group (Optional):"))
        self.group_combo = QComboBox()
        self.group_combo.addItem("None", None)
        for g in self.groups:
            self.group_combo.addItem(g['name'], g['id'])
        layout.addWidget(self.group_combo)

        btn_layout = QHBoxLayout()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setStyleSheet("background-color: #475569;")
        cancel_btn.clicked.connect(self.reject)
        
        ok_btn = QPushButton("Add Account")
        ok_btn.clicked.connect(self._on_ok)
        
        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(ok_btn)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def _on_ok(self):
        name = self.name_input.text().strip()
        if not name:
            QMessageBox.warning(self, "Error", "Account name required!")
            return
        self.result_data = {
            "name": name,
            "phone": self.phone_input.text().strip(),
            "platform": self.platform_combo.currentData(),
            "proxy": self.proxy_input.text().strip(),
            "group_id": self.group_combo.currentData()
        }
        self.accept()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config = self._load_config()
        self.account_manager = AccountManager()
        self.browser_manager = BrowserManager()
        self.current_account_id = None
        
        self._setup_ui()
        self._refresh_account_list()
        
        # Timer to update status
        self.timer = QTimer()
        self.timer.timeout.connect(self._update_status)
        self.timer.start(2000)

    def _load_config(self):
        try:
            with open('config.json', 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {"platforms": {}, "profiles_dir": "profiles"}

    def _setup_ui(self):
        self.setWindowTitle(self.config.get('app_name', 'Multi Platform Manager'))
        self.resize(self.config.get('window_width', 1400), self.config.get('window_height', 850))
        self.setStyleSheet("background-color: #0f172a;")

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ===== LEFT PANEL =====
        left_panel = QWidget()
        left_panel.setFixedWidth(280)
        left_panel.setStyleSheet("""
            QWidget {
                background-color: #1e293b;
                border-right: 2px solid #334155;
            }
        """)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(10, 10, 10, 10)
        left_layout.setSpacing(8)

        title = QLabel("Accounts")
        title.setStyleSheet("color: #14b8a6; font-size: 15px; font-weight: bold;")
        left_layout.addWidget(title)

        add_btn = QPushButton("+ Add Account")
        add_btn.setStyleSheet("""
            QPushButton {
                background-color: #14b8a6;
                color: white;
                border-radius: 6px;
                padding: 8px;
                font-weight: bold;
                font-size: 12px;
            }
            QPushButton:hover { background-color: #0d9488; }
        """)
        add_btn.clicked.connect(self._add_account)
        left_layout.addWidget(add_btn)

        # Group filter
        group_label = QLabel("Filter by Group:")
        group_label.setStyleSheet("color: #94a3b8; font-size: 10px;")
        left_layout.addWidget(group_label)

        self.group_filter = QComboBox()
        self.group_filter.setStyleSheet("""
            QComboBox {
                background-color: #0f172a;
                color: #e2e8f0;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 6px;
                font-size: 11px;
            }
        """)
        self.group_filter.currentIndexChanged.connect(self._refresh_account_list)
        left_layout.addWidget(self.group_filter)

        self.account_list = QListWidget()
        self.account_list.setStyleSheet("""
            QListWidget {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 4px;
            }
            QListWidget::item {
                padding: 10px;
                border-radius: 4px;
                margin: 2px;
                color: #e2e8f0;
            }
            QListWidget::item:selected {
                background-color: #14b8a6;
                color: white;
            }
            QListWidget::item:hover {
                background-color: #334155;
            }
        """)
        self.account_list.itemClicked.connect(self._on_account_clicked)
        left_layout.addWidget(self.account_list)

        del_btn = QPushButton("Delete Selected")
        del_btn.setStyleSheet("""
            QPushButton {
                background-color: #dc2626;
                color: white;
                border-radius: 6px;
                padding: 8px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #b91c1c; }
        """)
        del_btn.clicked.connect(self._delete_account)
        left_layout.addWidget(del_btn)

        # Close all button
        close_all_btn = QPushButton("Close All Chrome")
        close_all_btn.setStyleSheet("""
            QPushButton {
                background-color: #dc2626;
                color: white;
                border-radius: 6px;
                padding: 8px;
                font-size: 11px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #b91c1c; }
        """)
        close_all_btn.clicked.connect(self._close_all)
        left_layout.addWidget(close_all_btn)

        main_layout.addWidget(left_panel)

        # ===== RIGHT PANEL =====
        right_panel = QWidget()
        right_panel.setStyleSheet("background-color: #0f172a;")
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(40, 40, 40, 40)
        right_layout.setSpacing(20)

        # Title
        self.info_title = QLabel("Chrome Launcher Mode")
        self.info_title.setStyleSheet("color: #14b8a6; font-size: 24px; font-weight: bold;")
        self.info_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_layout.addWidget(self.info_title)

        # Description
        self.info_desc = QLabel(
            "Select an account from the left list to open in Chrome.\n\n"
            "Each account opens in a SEPARATE Chrome window\n"
            "with its own profile and proxy.\n\n"
            "You can open up to 30 accounts simultaneously."
        )
        self.info_desc.setStyleSheet("color: #94a3b8; font-size: 14px;")
        self.info_desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_layout.addWidget(self.info_desc)

        # Current account info
        self.current_info = QLabel("")
        self.current_info.setStyleSheet("""
            color: #14b8a6;
            font-size: 16px;
            font-weight: bold;
            padding: 20px;
            background-color: #1e293b;
            border-radius: 10px;
            border: 2px solid #334155;
        """)
        self.current_info.setAlignment(Qt.AlignmentFlag.AlignCenter)
        right_layout.addWidget(self.current_info)

        # Instructions
        instructions = QLabel(
            "HOW TO USE:\n\n"
            "1. Click any account on the left\n"
            "2. Chrome will open with that account's profile\n"
            "3. Login to Telegram / WhatsApp once\n"
            "4. Session will be saved in profile\n"
            "5. Next time, just click the account again\n\n"
            "Each Chrome window is independent:\n"
            "  - Separate profile\n"
            "  - Separate proxy (if set)\n"
            "  - Separate cookies/session"
        )
        instructions.setStyleSheet("""
            color: #64748b;
            font-size: 12px;
            padding: 20px;
            background-color: #1e293b;
            border-radius: 10px;
            border: 1px solid #334155;
        """)
        instructions.setAlignment(Qt.AlignmentFlag.AlignLeft)
        right_layout.addWidget(instructions)

        right_layout.addStretch()

        main_layout.addWidget(right_panel)

    def _get_platform_prefix(self, platform):
        info = self.config.get('platforms', {}).get(platform, {})
        return info.get('prefix', 'A')

    def _refresh_group_filter(self):
        self.group_filter.blockSignals(True)
        self.group_filter.clear()
        self.group_filter.addItem("All Groups", None)
        for g in self.account_manager.get_groups():
            self.group_filter.addItem(g['name'], g['id'])
        self.group_filter.blockSignals(False)

    def _refresh_account_list(self):
        self.account_list.clear()
        filter_group = self.group_filter.currentData()
        
        accounts = self.account_manager.get_all()
        for acc in accounts:
            if filter_group and acc.get('group_id') != filter_group:
                continue
            
            item = QListWidgetItem()
            is_running = self.browser_manager.is_running(acc['id'])
            status_icon = "🟢" if is_running else "⚪"
            text = f"{status_icon} {acc['name']}"
            if acc.get('proxy'):
                text += "  🔒"
            item.setText(text)
            item.setData(Qt.ItemDataRole.UserRole, acc['id'])
            self.account_list.addItem(item)

    def _update_status(self):
        # Refresh status indicators
        for i in range(self.account_list.count()):
            item = self.account_list.item(i)
            account_id = item.data(Qt.ItemDataRole.UserRole)
            acc = self.account_manager.get_by_id(account_id)
            if acc:
                is_running = self.browser_manager.is_running(account_id)
                status_icon = "🟢" if is_running else "⚪"
                text = f"{status_icon} {acc['name']}"
                if acc.get('proxy'):
                    text += "  🔒"
                item.setText(text)

    def _on_account_clicked(self, item):
        account_id = item.data(Qt.ItemDataRole.UserRole)
        self._load_account(account_id)

    def _load_account(self, account_id):
        account = self.account_manager.get_by_id(account_id)
        if not account:
            return
        
        # Get platform URL
        platform_info = self.config.get('platforms', {}).get(account['platform'], {})
        url = platform_info.get('url', 'https://web.telegram.org/')
        
        # Launch Chrome
        success = self.browser_manager.launch_chrome(
            account_id=account_id,
            profile_name=account['profile_name'],
            url=url,
            proxy=account.get('proxy') or None
        )
        
        if success:
            self.account_manager.update_account(account_id, status='active')
            self.current_account_id = account_id
            
            proxy_info = f"🔒 Proxy: {account['proxy'][:30]}..." if account.get('proxy') else "🌐 No Proxy"
            
            self.current_info.setText(
                f"✓ Chrome launched for: {account['name']}\n"
                f"Profile: {account['profile_name']}\n"
                f"{proxy_info}\n\n"
                f"Login in the Chrome window."
            )
            self._refresh_account_list()
        else:
            QMessageBox.warning(self, "Error", "Failed to launch Chrome!")

    def _add_account(self):
        if self.account_manager.count() >= self.config.get('max_accounts', 30):
            QMessageBox.warning(self, "Limit", "Maximum accounts reached!")
            return
        
        groups = self.account_manager.get_groups()
        dialog = AddAccountDialog(self.config, groups, self)
        
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.result_data
            
            # Check limit before adding
            platform = data['platform']
            current_count = len([a for a in self.account_manager.get_all() if a['platform'] == platform])
            
            # WhatsApp limit: 3
            if platform == 'whatsapp' and current_count >= 3 and not data.get('proxy'):
                reply = QMessageBox.warning(
                    self, "⚠️ Warning / သတိပေးချက်",
                    f"⚠️ WhatsApp Account {current_count + 1} ခုမြောက် ထည့်တော့မည်။\n"
                    f"Adding WhatsApp Account #{current_count + 1}\n\n"
                    f"📌 မြန်မာ: WhatsApp 3 ခုထက်ပိုပြီး Proxy မသုံးရင် Ban ခံရနိုင်ပါတယ်။\n"
                    f"📌 English: More than 3 WhatsApp accounts without proxy may get banned.\n\n"
                    f"💡 Proxy ထည့်ဖို့ လိုအပ်ပါတယ်။\n"
                    f"💡 Please add a proxy to stay safe.\n\n"
                    f"Continue လုပ်မလား? / Continue?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply != QMessageBox.StandardButton.Yes:
                    return
            
            # Telegram limit: 6
            if platform == 'telegram' and current_count >= 6 and not data.get('proxy'):
                reply = QMessageBox.warning(
                    self, "⚠️ Warning / သတိပေးချက်",
                    f"⚠️ Telegram Account {current_count + 1} ခုမြောက် ထည့်တော့မည်။\n"
                    f"Adding Telegram Account #{current_count + 1}\n\n"
                    f"📌 မြန်မာ: Telegram 6 ခုထက်ပိုပြီး Proxy မသုံးရင် သံသယဖြစ်နိုင်ပါတယ်။\n"
                    f"📌 English: More than 6 Telegram accounts without proxy may trigger suspicion.\n\n"
                    f"💡 Proxy ထည့်ဖို့ လိုအပ်ပါတယ်။\n"
                    f"💡 Please add a proxy to stay safe.\n\n"
                    f"Continue လုပ်မလား? / Continue?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply != QMessageBox.StandardButton.Yes:
                    return
            
            prefix = self._get_platform_prefix(data['platform'])
            name = data['name']
            if not name.upper().startswith(prefix):
                name = f"{prefix}{name}"
            
            self.account_manager.add_account(
                name=name,
                phone=data['phone'],
                platform=data['platform'],
                group_id=data['group_id'],
                proxy=data['proxy']
            )
            self._refresh_account_list()

    def _delete_account(self):
        item = self.account_list.currentItem()
        if not item:
            QMessageBox.information(self, "Info", "Select an account first.")
            return
        
        account_id = item.data(Qt.ItemDataRole.UserRole)
        account = self.account_manager.get_by_id(account_id)
        if not account:
            return
        
        reply = QMessageBox.question(
            self, "Confirm Delete",
            f"Delete '{account['name']}'?\nProfile data will also be deleted.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            self.browser_manager.close_account(account_id)
            self.browser_manager.delete_profile(account['profile_name'])
            self.account_manager.remove_account(account_id)
            self._refresh_account_list()

    def _close_all(self):
        reply = QMessageBox.question(
            self, "Close All",
            "Close all Chrome windows?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.browser_manager.close_all()
            self._refresh_account_list()


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
