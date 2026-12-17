import sys
import os
import json
import shutil
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QListWidget, QListWidgetItem, QPushButton, QLabel, QLineEdit,
    QDialog, QMessageBox, QComboBox
)
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage

from account_manager import AccountManager


class AddAccountDialog(QDialog):
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self.result_data = None
        self._setup_ui()

    def _setup_ui(self):
        self.setWindowTitle("Add Account")
        self.setFixedSize(400, 300)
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

        layout.addWidget(QLabel("Phone Number (Optional):"))
        self.phone_input = QLineEdit()
        self.phone_input.setPlaceholderText("e.g., +95 9xxx xxx xxx")
        layout.addWidget(self.phone_input)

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
            QMessageBox.warning(self, "Error", "Account name is required!")
            return
        self.result_data = {
            "name": name,
            "phone": self.phone_input.text().strip(),
            "platform": self.platform_combo.currentData()
        }
        self.accept()


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config = self._load_config()
        self.account_manager = AccountManager()
        self.profiles = {}
        self.views = {}
        self.current_account_id = None
        
        self._setup_ui()
        self._refresh_account_list()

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

        # LEFT PANEL
        left_panel = QWidget()
        left_panel.setFixedWidth(230)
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

        main_layout.addWidget(left_panel)

        # RIGHT PANEL
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)

        self.placeholder = QLabel("Select an account from the left to open")
        self.placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.placeholder.setStyleSheet("""
            color: #64748b;
            font-size: 14px;
            background-color: #0f172a;
            padding: 40px;
        """)
        right_layout.addWidget(self.placeholder)

        main_layout.addWidget(right_panel)
        self.right_layout = right_layout

    def _get_platform_prefix(self, platform):
        info = self.config.get('platforms', {}).get(platform, {})
        return info.get('prefix', 'A')

    def _refresh_account_list(self):
        self.account_list.clear()
        accounts = self.account_manager.get_all()
        
        for acc in accounts:
            item = QListWidgetItem()
            status_dot = "●" if acc.get('status') == 'active' else "○"
            item.setText(f"{status_dot} {acc['name']}")
            item.setData(Qt.ItemDataRole.UserRole, acc['id'])
            self.account_list.addItem(item)

    def _on_account_clicked(self, item):
        account_id = item.data(Qt.ItemDataRole.UserRole)
        self._load_account(account_id)

    def _load_account(self, account_id):
        account = self.account_manager.get_by_id(account_id)
        if not account:
            return
        
        self.placeholder.hide()
        
        if account_id in self.views:
            for vid, view in self.views.items():
                if vid != account_id:
                    view.hide()
            self.views[account_id].show()
            self.current_account_id = account_id
            return
        
        profile_name = account['profile_name']
        
        if profile_name not in self.profiles:
            profile_path = os.path.join(self.config.get('profiles_dir', 'profiles'), profile_name)
            os.makedirs(profile_path, exist_ok=True)
            
            profile = QWebEngineProfile(profile_name, self)
            profile.setPersistentStoragePath(profile_path)
            profile.setCachePath(os.path.join(profile_path, 'cache'))
            profile.setPersistentCookiesPolicy(QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies)
            
            profile.setHttpUserAgent(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            )
            
            self.profiles[profile_name] = profile
        
        profile = self.profiles[profile_name]
        page = QWebEnginePage(profile, self)
        view = QWebEngineView()
        view.setPage(page)
        
        for vid, v in self.views.items():
            if vid != account_id:
                v.hide()
        
        self.right_layout.addWidget(view)
        self.views[account_id] = view
        
        platform_info = self.config.get('platforms', {}).get(account['platform'], {})
        url = platform_info.get('url', 'https://web.telegram.org/')
        
        view.load(QUrl(url))
        view.show()
        
        self.current_account_id = account_id
        
        self.account_manager.update_account(account_id, status='active')
        self._refresh_account_list()

    def _add_account(self):
        if self.account_manager.count() >= self.config.get('max_accounts', 30):
            QMessageBox.warning(self, "Limit", "Maximum accounts reached!")
            return
        
        dialog = AddAccountDialog(self.config, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.result_data
            prefix = self._get_platform_prefix(data['platform'])
            name = data['name']
            if not name.upper().startswith(prefix):
                name = f"{prefix}{name}"
            
            self.account_manager.add_account(
                name=name,
                phone=data['phone'],
                platform=data['platform']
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
            if account_id in self.views:
                self.views[account_id].deleteLater()
                del self.views[account_id]
            
            profile_path = os.path.join(self.config.get('profiles_dir', 'profiles'), account['profile_name'])
            if os.path.exists(profile_path):
                shutil.rmtree(profile_path)
            
            self.account_manager.remove_account(account_id)
            self._refresh_account_list()


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
