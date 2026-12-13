import os
from pathlib import Path

def details(root=Path("/sys/bus/usb/devices")):
    if os.name == "nt":
        import pythoncom, wmi
        from .probes import _vid_pid
        pythoncom.CoInitialize()
        try:
            return [dict(product=d.Name,vid=_vid_pid(d.DeviceID)[0],pid=_vid_pid(d.DeviceID)[1],
                         driver=d.Service,status=d.Status,device_class=d.PNPClass,error=d.ConfigManagerErrorCode)
                    for d in wmi.WMI().Win32_PnPEntity()
                    if (d.DeviceID or "").upper().startswith("USB\\") and d.Present is not False]
        finally:
            pythoncom.CoUninitialize()
    root = Path(root)
    def read(p):
        try:
            return p.read_text().strip()
        except OSError:
            return ""
    result = []
    for p in sorted(root.iterdir()) if root.is_dir() else []:
        vid, pid = read(p/"idVendor"), read(p/"idProduct")
        if not vid or not pid:
            continue
        bus, dev = read(p/"busnum"), read(p/"devnum")
        node = Path("/dev/bus/usb")/bus.zfill(3)/dev.zfill(3)
        interfaces = []
        for i in sorted(root.glob(p.name+":*")):
            interfaces.append({"class":read(i/"bInterfaceClass"),"subclass":read(i/"bInterfaceSubClass"),"protocol":read(i/"bInterfaceProtocol"),"driver":(i/"driver").resolve().name if (i/"driver").is_symlink() else ""})
        result.append({"product":read(p/"product"),"vid":vid,"pid":pid,"speed_mbps":read(p/"speed"),"usb_version":read(p/"version"),"bus":bus,"device":dev,"readable":os.access(node,os.R_OK),"writable":os.access(node,os.W_OK),"interfaces":interfaces})
    return result
