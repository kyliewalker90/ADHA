_pyhome = os.path.join(scriptdir, "Python")
_tcl = os.path.join(_pyhome, "tcl", "tcl8.6")
_tk = os.path.join(_pyhome, "tcl", "tk8.6")
if os.path.isdir(_tcl):
    os.environ["TCL_LIBRARY"] = _tcl
if os.path.isdir(_tk):
    os.environ["TK_LIBRARY"] = _tk
for _folder in (_pyhome, os.path.join(_pyhome, "DLLs")):
    if os.path.isdir(_folder):
        os.environ["PATH"] = _folder + os.pathsep + os.environ.get("PATH", "")
        if hasattr(os, "add_dll_directory"):
            os.add_dll_directory(_folder)

def _adha_excepthook(etype, value, tb):
    import traceback
    text = "".join(traceback.format_exception(etype, value, tb))
    log = None
    try:
        base = os.environ.get("LOCALAPPDATA") or appdata
        folder = os.path.join(base, "ADHA")
        os.makedirs(folder, exist_ok=True)
        log = os.path.join(folder, "startup-error.log")
        with open(log, "w", encoding="utf-8") as handle:
            handle.write(text)
    except Exception:
        pass
    if os.name == "nt":
        import ctypes
        shown = text[-1400:]
        if log:
            shown += "\n\n" + log
        ctypes.windll.user32.MessageBoxW(None, shown, "ADHA Pro failed to start", 0x10)


sys.excepthook = _adha_excepthook
