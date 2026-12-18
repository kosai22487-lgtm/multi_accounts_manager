import sys
import os
import json
import shutil
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QListWidget, QListWidgetItem, QPushButton, QLabel, QLineEdit,
    QDialog, QMessageBox, QComboBox, QFileDialog, QInputDialog, QMenu
)
from PyQt6.QtCore import Qt, QUrl, QTimer
from PyQt6.QtGui import QColor, QAction
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEngineProfile, QWebEnginePage, QWebEngineProxyConfig

from account_manager import AccountManager


class AddAccountDialog(QDialog):
    def __init__(self, config, groups, parent=None):
        super().__init__(parent)
        self.config = config
        self.groups = groups
        self.result_data = None
        self._setup_ui()

    def _setup_ui(self):
        self.setWindowTitle("Add Account")
        self.setFixedSize(420, 380)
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
        layout.setSpacing(8)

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

        layout.addWidget(QLabel("Group (Optional):"))
        self.group_combo = QComboBox()
        self.group_combo.addItem("No Group", None)
        for g in self.groups:
            self.group_combo.addItem(g['name'], g['id'])
        layout.addWidget(self.group_combo)

        layout.addWidget(QLabel("Proxy (Optional):"))
        self.proxy_input = QLineEdit()
        self.proxy_input.setPlaceholderText("e.g., http://user:pass@ip:port")
        layout.addWidget(self.proxy_input)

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
            "platform": self.platform_combo.currentData(),
            "group_id": self.group_combo.currentData(),
            "proxy": self.proxy_input.text().strip()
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
        self.current_filter_group = None
        self.retry_timers = {}
        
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

        # ===== LEFT PANEL =====
        left_panel = QWidget()
        left_panel.setFixedWidth(240)
        left_panel.setStyleSheet("""
            QWidget {
                background-color: #1e293b;
                border-right: 2px solid #334155;
            }
        """)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(10, 10, 10, 10)
        left_layout.setSpacing(6)

        title = QLabel("Accounts")
        title.setStyleSheet("color: #14b8a6; font-size: 15px; font-weight: bold;")
        left_layout.addWidget(title)

        # Add button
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
        filter_layout = QHBoxLayout()
        filter_label = QLabel("Filter:")
        filter_label.setStyleSheet("color: #94a3b8; font-size: 11px;")
        filter_layout.addWidget(filter_label)
        
        self.filter_combo = QComboBox()
        self.filter_combo.setStyleSheet("""
            QComboBox {
                background-color: #0f172a;
                color: #e2e8f0;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 4px;
                font-size: 11px;
            }
        """)
        self.filter_combo.currentIndexChanged.connect(self._on_filter_changed)
        filter_layout.addWidget(self.filter_combo)
        left_layout.addLayout(filter_layout)

        # Account list
        self.account_list = QListWidget()
        self.account_list.setStyleSheet("""
            QListWidget {
                background-color: #0f172a;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 4px;
            }
            QListWidget::item {
                padding: 8px;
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

        # Bottom buttons
        btn_row = QHBoxLayout()
        
        del_btn = QPushButton("Delete")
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
        btn_row.addWidget(del_btn)

        self.menu_btn = QPushButton("⋮")
        self.menu_btn.setFixedWidth(32)
        self.menu_btn.setStyleSheet("""
            QPushButton {
                background-color: #475569;
                color: white;
                border-radius: 6px;
                padding: 8px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #64748b; }
        """)
        self.menu_btn.clicked.connect(self._show_menu)
        btn_row.addWidget(self.menu_btn)
        
        left_layout.addLayout(btn_row)

        main_layout.addWidget(left_panel)

        # ===== RIGHT PANEL =====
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

        # Update filter combo after UI setup
        self._refresh_filter_combo()

    def _refresh_filter_combo(self):
        self.filter_combo.blockSignals(True)
        current = self.filter_combo.currentData()
        self.filter_combo.clear()
        self.filter_combo.addItem("All Groups", None)
        for g in self.account_manager.get_groups():
            self.filter_combo.addItem(g['name'], g['id'])
        # Restore selection
        if current is not None:
            idx = self.filter_combo.findData(current)
            if idx >= 0:
                self.filter_combo.setCurrentIndex(idx)
        self.filter_combo.blockSignals(False)

    def _on_filter_changed(self, index):
        self.current_filter_group = self.filter_combo.currentData()
        self._refresh_account_list()

    def _refresh_account_list(self):
        self.account_list.clear()
        accounts = self.account_manager.get_by_group(self.current_filter_group)
        
        for acc in accounts:
            item = QListWidgetItem()
            status = acc.get('status', 'offline')
            
            # Status indicator
            if status == 'active':
                dot = "🟢"
            elif status == 'error':
                dot = "🔴"
            else:
                dot = "⚪"
            
            # Group badge
            group_name = ""
            if acc.get('group_id'):
                g = self.account_manager.get_group_by_id(acc['group_id'])
                if g:
                    group_name = f" [{g['name']}]"
            
            item.setText(f"{dot} {acc['name']}{group_name}")
            item.setData(Qt.ItemDataRole.UserRole, acc['id'])
            
            # Color based on status
            if status == 'active':
                item.setForeground(QColor('#10b981'))
            elif status == 'error':
                item.setForeground(QColor('#ef4444'))
            else:
                item.setForeground(QColor('#e2e8f0'))
            
            self.account_list.addItem(item)

    def _on_account_clicked(self, item):
        account_id = item.data(Qt.ItemDataRole.UserRole)
        self._load_account(account_id)

    def _load_account(self, account_id):
        account = self.account_manager.get_by_id(account_id)
        if not account:
            return
        
        self.placeholder.hide()
        
        # If view exists, show
        if account_id in self.views:
            for vid, view in self.views.items():
                if vid != account_id:
                    view.hide()
            self.views[account_id].show()
            self.current_account_id = account_id
            # Reset retry
            self.account_manager.reset_retry(account_id)
            self._refresh_account_list()
            return
        
        # Create new view with proxy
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
        
        # Hide others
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
        self.account_manager.reset_retry(account_id)
        self._refresh_account_list()

    def _add_account(self):
        if self.account_manager.count() >= self.config.get('max_accounts', 30):
            QMessageBox.warning(self, "Limit", "Maximum accounts reached!")
            return
        
        dialog = AddAccountDialog(self.config, self.account_manager.get_groups(), self)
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

    def _get_platform_prefix(self, platform):
        info = self.config.get('platforms', {}).get(platform, {})
        return info.get('prefix', 'A')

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

    def _show_menu(self):
        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu {
                background-color: #1e293b;
                color: #e2e8f0;
                border: 1px solid #334155;
                border-radius: 6px;
                padding: 4px;
            }
            QMenu::item {
                padding: 8px 20px;
                border-radius: 4px;
            }
            QMenu::item:selected {
                background-color: #14b8a6;
            }
        """)
        
        # Group actions
        action_add_group = QAction("+ Add Group", self)
        action_add_group.triggered.connect(self._add_group)
        menu.addAction(action_add_group)
        
        action_manage_groups = QAction("Manage Groups", self)
        action_manage_groups.triggered.connect(self._manage_groups)
        menu.addAction(action_manage_groups)
        
        menu.addSeparator()
        
        # Backup/Restore
        action_backup = QAction("Export Backup", self)
        action_backup.triggered.connect(self._export_backup)
        menu.addAction(action_backup)
        
        action_restore = QAction("Import Backup", self)
        action_restore.triggered.connect(self._import_backup)
        menu.addAction(action_restore)
        
        menu.exec(self.menu_btn.mapToGlobal(self.menu_btn.rect().bottomLeft()))

    def _add_group(self):
        name, ok = QInputDialog.getText(self, "Add Group", "Group Name:")
        if ok and name.strip():
            self.account_manager.add_group(name.strip())
            self._refresh_filter_combo()

    def _manage_groups(self):
        groups = self.account_manager.get_groups()
        if not groups:
            QMessageBox.information(self, "Info", "No groups yet.")
            return
        
        group_names = [f"{g['id']}: {g['name']}" for g in groups]
        selected, ok = QInputDialog.getItem(
            self, "Manage Groups", "Select group to delete:",
            group_names, 0, False
        )
        if ok:
            group_id = int(selected.split(":")[0])
            reply = QMessageBox.question(
                self, "Confirm Delete",
                f"Delete group '{selected}'?\nAccounts in this group will be unassigned.",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                self.account_manager.remove_group(group_id)
                self._refresh_filter_combo()
                self._refresh_account_list()

    def _export_backup(self):
        filepath, _ = QFileDialog.getSaveFileName(
            self, "Export Backup", "backup.json", "JSON Files (*.json)"
        )
        if filepath:
            if self.account_manager.export_data(filepath):
                QMessageBox.information(self, "Success", f"Backup exported to:\n{filepath}")
            else:
                QMessageBox.warning(self, "Error", "Failed to export backup.")

    def _import_backup(self):
        filepath, _ = QFileDialog.getOpenFileName(
            self, "Import Backup", "", "JSON Files (*.json)"
        )
        if filepath:
            reply = QMessageBox.question(
                self, "Confirm Import",
                "This will replace all current accounts and groups.\nContinue?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                if self.account_manager.import_data(filepath):
                    self._refresh_filter_combo()
                    self._refresh_account_list()
                    QMessageBox.information(self, "Success", "Backup imported successfully.")
                else:
                    QMessageBox.warning(self, "Error", "Failed to import backup.")


def main():
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == '__main__':
    main()
