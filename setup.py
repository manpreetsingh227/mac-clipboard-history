from setuptools import setup

APP = ["clipboard_history.py"]
OPTIONS = {
    "argv_emulation": True,
    "packages": ["rumps", "AppKit"],
    "plist": {
        "LSUIElement": True,        # run as background (menu bar only)
        "CFBundleName": "ClipboardHistory",
        "CFBundleDisplayName": "ClipboardHistory",
        "CFBundleIdentifier": "com.yourname.clipboardhistory",
    },
}

setup(
    app=APP,
    options={"py2app": OPTIONS},
    setup_requires=["py2app"],
)
