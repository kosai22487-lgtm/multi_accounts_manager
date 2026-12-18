with open('app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace old warning block with bilingual version
old_whatsapp = '''            # WhatsApp limit: 3
            if platform == 'whatsapp' and current_count >= 3:
                if not data['proxy']:
                    reply = QMessageBox.warning(
                        self, "⚠️ Warning",
                        f"WhatsApp Account {current_count + 1} ခုမြောက် ထည့်တော့မည်။\\n\\n"
                        f"WhatsApp 3 ခုထက်ပိုပြီး Proxy မသုံးရင် Ban ခံရနိုင်ပါတယ်။\\n\\n"
                        f"Proxy ထည့်ဖို့ လိုအပ်ပါတယ်။\\n\\n"
                        f"Continue လုပ်မလား?",
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                    )
                    if reply != QMessageBox.StandardButton.Yes:
                        return'''

new_whatsapp = '''            # WhatsApp limit: 3
            if platform == 'whatsapp' and current_count >= 3:
                if not data['proxy']:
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
                        return'''

old_telegram = '''            # Telegram limit: 6
            if platform == 'telegram' and current_count >= 6:
                if not data['proxy']:
                    reply = QMessageBox.warning(
                        self, "⚠️ Warning",
                        f"Telegram Account {current_count + 1} ခုမြောက် ထည့်တော့မည်။\\n\\n"
                        f"Telegram 6 ခုထက်ပိုပြီး Proxy မသုံးရင် သံသယဖြစ်နိုင်ပါတယ်။\\n\\n"
                        f"Proxy ထည့်ဖို့ လိုအပ်ပါတယ်။\\n\\n"
                        f"Continue လုပ်မလား?",
                        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                    )
                    if reply != QMessageBox.StandardButton.Yes:
                        return'''

new_telegram = '''            # Telegram limit: 6
            if platform == 'telegram' and current_count >= 6:
                if not data['proxy']:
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
                        return'''

if old_whatsapp in content:
    content = content.replace(old_whatsapp, new_whatsapp)
    print("SUCCESS: WhatsApp warning updated (bilingual).")
else:
    print("WARNING: WhatsApp warning block not found.")

if old_telegram in content:
    content = content.replace(old_telegram, new_telegram)
    print("SUCCESS: Telegram warning updated (bilingual).")
else:
    print("WARNING: Telegram warning block not found.")

with open('app.py', 'w', encoding='utf-8') as f:
    f.write(content)
