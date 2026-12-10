import re
import subprocess
from pathlib import Path

def adb(serial, *args):
    if not serial:
        raise ValueError("Select an authorized ADB device")
    result = subprocess.run(["adb","-s",serial,*args],capture_output=True,text=True,timeout=180)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip() or "ADB failed")
    return result.stdout

def packages(serial):
    return sorted(line[8:].strip() for line in adb(serial,"shell","pm","list","packages","-3").splitlines() if line.startswith("package:"))

def backup_apk(serial, package, destination):
    if not re.fullmatch(r"[A-Za-z0-9_]+(?:\.[A-Za-z0-9_]+)+",package):
        raise ValueError("Invalid package name")
    paths = [line[8:].strip() for line in adb(serial,"shell","pm","path",package).splitlines() if line.startswith("package:")]
    if not paths:
        raise ValueError("No APK paths reported")
    root = Path(destination)/package
    root.mkdir(exist_ok=False)
    for i, path in enumerate(paths):
        if not path.startswith("/") or not path.endswith(".apk"):
            raise ValueError("Invalid APK path")
        adb(serial,"pull",path,str(root/f"{i:03d}-{Path(path).name}"))
    return len(paths)

def restore_apk(serial, folder):
    paths = sorted(Path(folder).glob("*.apk"))
    if not paths:
        raise ValueError("No APK files found")
    return adb(serial,"install-multiple" if len(paths)>1 else "install",*[str(p) for p in paths])
