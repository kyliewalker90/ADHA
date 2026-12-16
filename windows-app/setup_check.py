"""Offline checks run in the new environment before publishing a shortcut."""
import tkinter
import unittest
import sys
from adha_pro.ui.app import AuditorWindow
from adha_pro.core import portable, apps
from adha_pro.diagnostics.support import export_support
import pythoncom, win32com.client
root = tkinter.Tk()
root.withdraw()
root.update()
root.destroy()
suite = unittest.TestSuite()
for name in ("updates","reboot","windows_portable","resume","storage","transfer","jobs","encrypted_backup","support"):
    suite.addTests(unittest.defaultTestLoader.discover("tests", pattern="test_" + name + ".py"))
if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
    sys.exit(1)
