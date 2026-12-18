with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

if 'WhatsApp Account' in content:
    print("WARNING: Warning already exists.")
else:
    # Find the exact line
    target = "            prefix = self._get_platform_prefix(data['platform'])"
    
    if target in content:
        warning_code = """            # Check limit before adding
            platform = data['platform']
            current_count = len([a for a in self.account_manager.get_all() if a['platform'] == platform])
            
            # WhatsApp limit: 3
            if platform == 'whatsapp' and current_count >= 3 and not data.get('proxy'):
                reply = QMessageBox.warning(
                    self, "⚠️ Warning / သတိပေးချက်",
                    f"⚠️ WhatsApp Account {current_count + 1} ခုမြောက် ထည့်တော့မည်။\\n"
                    f"Adding WhatsApp Account #{current_count + 1}\\n\\n"
                    f"📌 မြန်မာ: WhatsApp 3 ခုထက်ပိုပြီး Proxy မသုံးရင် Ban ခံရနိုင်ပါတယ်။\\n"
                    f"📌 English: More than 3 WhatsApp accounts without proxy may get banned.\\n\\n"
                    f"💡 Proxy ထည့်ဖို့ လိုအပ်ပါတယ်။\\n"
                    f"💡 Please add a proxy to stay safe.\\n\\n"
                    f"Continue လုပ်မလား? / Continue?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply != QMessageBox.StandardButton.Yes:
                    return
            
            # Telegram limit: 6
            if platform == 'telegram' and current_count >= 6 and not data.get('proxy'):
                reply = QMessageBox.warning(
                    self, "⚠️ Warning / သတိပေးချက်",
                    f"⚠️ Telegram Account {current_count + 1} ခုမြောက် ထည့်တော့မည်။\\n"
                    f"Adding Telegram Account #{current_count + 1}\\n\\n"
                    f"📌 မြန်မာ: Telegram 6 ခုထက်ပိုပြီး Proxy မသုံးရင် သံသယဖြစ်နိုင်ပါတယ်။\\n"
                    f"📌 English: More than 6 Telegram accounts without proxy may trigger suspicion.\\n\\n"
                    f"💡 Proxy ထည့်ဖို့ လိုအပ်ပါတယ်။\\n"
                    f"💡 Please add a proxy to stay safe.\\n\\n"
                    f"Continue လုပ်မလား? / Continue?",
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply != QMessageBox.StandardButton.Yes:
                    return
            
            prefix = self._get_platform_prefix(data['platform'])"""
        
        content = content.replace(target, warning_code, 1)
        with open('app.py', 'w', encoding='utf-8') as f:
            f.write(content)
        print("SUCCESS: Bilingual warning added.")
    else:
        print("WARNING: Target line not found.")
