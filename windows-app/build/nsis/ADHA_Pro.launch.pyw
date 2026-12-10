#!python3.12
import sys, os
import site
scriptdir, script = os.path.split(os.path.abspath(__file__))
installdir = scriptdir  # for compatibility with commands
pkgdir = os.path.join(scriptdir, 'pkgs')
sys.path.insert(0, pkgdir)
# Ensure .pth files in pkgdir are handled properly
site.addsitedir(pkgdir)
os.environ['PYTHONPATH'] = pkgdir + os.pathsep + os.environ.get('PYTHONPATH', '')

_pyhome = os.path.join(scriptdir, 'Python')
_tcl = os.path.join(_pyhome, 'tcl', 'tcl8.6')
_tk = os.path.join(_pyhome, 'tcl', 'tk8.6')
if os.path.isdir(_tcl):
    os.environ['TCL_LIBRARY'] = _tcl
if os.path.isdir(_tk):
    os.environ['TK_LIBRARY'] = _tk
_dlls = os.path.join(_pyhome, 'DLLs')
if os.path.isdir(_dlls):
    os.environ['PATH'] = _dlls + os.pathsep + os.environ.get('PATH', '')
    if hasattr(os, 'add_dll_directory'):
        os.add_dll_directory(_dlls)
if os.path.isdir(_pyhome):
    os.environ['PATH'] = _pyhome + os.pathsep + os.environ.get('PATH', '')
    if hasattr(os, 'add_dll_directory'):
        os.add_dll_directory(_pyhome)


# APPDATA should always be set, but in case it isn't, try user home
# If none of APPDATA, HOME, USERPROFILE or HOMEPATH are set, this will fail.
appdata = os.environ.get('APPDATA', None) or os.path.expanduser('~')

if 'pythonw' in sys.executable:
    # Running with no console - send all stdstream output to a file.
    kw = {'errors': 'replace'} if (sys.version_info[0] >= 3) else {}
    sys.stdout = sys.stderr = open(os.path.join(appdata, script+'.log'), 'w', **kw)
else:
    # In a console. But if the console was started just for this program, it
    # will close as soon as we exit, so write the traceback to a file as well.
    def excepthook(etype, value, tb):
        "Write unhandled exceptions to a file and to stderr."
        import traceback
        traceback.print_exception(etype, value, tb)
        with open(os.path.join(appdata, script+'.log'), 'w') as f:
            traceback.print_exception(etype, value, tb, file=f)
    sys.excepthook = excepthook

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

if __name__ == '__main__':
    from adha_pro.main import main
    main()
