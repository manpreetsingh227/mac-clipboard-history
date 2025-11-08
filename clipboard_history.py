import os
import json
import rumps
from AppKit import NSPasteboard, NSPasteboardTypeString

# ---------- Config ----------

MAX_ITEMS = 50
POLL_INTERVAL = 0.3  # seconds

HISTORY_FILE = os.path.expanduser(
    "~/Library/Application Support/ClipboardHistory/history.json"
)


# ---------- Persistence ----------

def load_history():
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return [str(x) for x in data]
        return []
    except FileNotFoundError:
        return []
    except Exception:
        return []  # if corrupted etc.


def save_history(history):
    try:
        os.makedirs(os.path.dirname(HISTORY_FILE), exist_ok=True)
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=2)
    except Exception:
        # don't crash on save issues
        pass


# ---------- Main App ----------

class ClipboardHistoryApp(rumps.App):
    def __init__(self):
        # "LSUIElement" in packaging will make this menu-bar-only later
        super(ClipboardHistoryApp, self).__init__("📋", quit_button=None)

        self.pboard = NSPasteboard.generalPasteboard()
        self.last_change_count = self.pboard.changeCount()

        self.history = load_history()

        self._build_menu()

        # Poll clipboard for changes
        self.timer = rumps.Timer(self.check_clipboard, POLL_INTERVAL)
        self.timer.start()

        # Global hotkey: Option+Command+V opens quick selector
        # (Requires Accessibility permission when packaged)
        try:
            self.hotkey = rumps.HotKey(
                key="v",
                modifier="command+option",
                callback=self._hotkey_select_entry,
            )
            self.hotkey.start()
        except Exception:
            # hotkey failing shouldn't kill the app in dev
            self.hotkey = None

    # ----- Clipboard watching -----

    def check_clipboard(self, _):
        change_count = self.pboard.changeCount()
        if change_count != self.last_change_count:
            self.last_change_count = change_count
            self._save_current_clip()

    def _save_current_clip(self):
        content = self.pboard.stringForType_(NSPasteboardTypeString)
        if not content:
            return
        self._add_to_history(content)

    # ----- History management -----

    def _add_to_history(self, text):
        text = (text or "").strip()
        if not text:
            return

        # Move existing entry to top if it exists
        if text in self.history:
            self.history.remove(text)

        self.history.insert(0, text)
        if len(self.history) > MAX_ITEMS:
            self.history = self.history[:MAX_ITEMS]

        save_history(self.history)
        self._build_menu()

    def _clear_history(self, _):
        self.history = []
        save_history(self.history)
        self._build_menu()

    # ----- Custom entries -----

    def _add_custom_entry(self, _):
        win = rumps.Window(
            title="Add custom snippet",
            message="Enter the text you want to save:",
            default_text="",
            ok="Save",
            cancel=True,
        )
        response = win.run()
        if response.clicked:
            text = (response.text or "").strip()
            if text:
                self._add_to_history(text)

    # ----- Menu UI -----

    def _build_menu(self):
        self.menu.clear()

        if not self.history:
            self.menu.add(rumps.MenuItem("No items yet", callback=None))
        else:
            for idx, text in enumerate(self.history, start=1):
                label = f"{idx}. {self._shorten(text)}"
                item = rumps.MenuItem(
                    label,
                    callback=lambda _, t=text: self._set_clipboard(t),
                )
                self.menu.add(item)

        self.menu.add(rumps.separator)
        self.menu.add(
            rumps.MenuItem("Add custom entry…", callback=self._add_custom_entry)
        )
        self.menu.add(rumps.MenuItem("Clear history", callback=self._clear_history))
        self.menu.add(rumps.MenuItem("Quit", callback=self._quit))

    @staticmethod
    def _shorten(text, length=60):
        one_line = text.replace("\n", " ").strip()
        return (one_line[:length] + "…") + ("…" if len(one_line) > length else "")

    # ----- Actions -----

    def _set_clipboard(self, text):
        self.pboard.clearContents()
        self.pboard.setString_forType_(text, NSPasteboardTypeString)

    def _quit(self, _):
        rumps.quit_application()

    # ----- Hotkey selector (⌥⌘V) -----

    def _hotkey_select_entry(self, _):
        if not self.history:
            rumps.notification("Clipboard History", "", "No items in history yet.")
            return

        max_show = min(10, len(self.history))
        lines = []
        for i in range(max_show):
            lines.append(f"{i+1}. {self._shorten(self.history[i], 50)}")
        msg = "Select an entry number to copy:\n\n" + "\n".join(lines)

        win = rumps.Window(
            message=msg,
            title="Clipboard History",
            default_text="",
            ok="Use",
            cancel=True,
        )
        response = win.run()
        if not response.clicked:
            return

        choice = (response.text or "").strip()
        if not choice.isdigit():
            return

        idx = int(choice) - 1
        if 0 <= idx < max_show:
            selected = self.history[idx]
            self._set_clipboard(selected)
            # Now user just presses ⌘V in target app.

if __name__ == "__main__":
    ClipboardHistoryApp().run()
