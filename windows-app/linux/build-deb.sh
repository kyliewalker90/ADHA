#!/bin/sh
set -eu
root=$(CDPATH= cd -- "$(dirname "$0")/../.." && pwd)
stage=$(mktemp -d)
wheels=$(mktemp -d)
cleanup() {
    rm -rf "$stage" "$wheels"
}
trap cleanup EXIT HUP INT TERM
app="$stage/usr/lib/adha-pro"
tarball="$wheels/cpython312.tar.gz"
url="https://github.com/astral-sh/python-build-standalone/releases/download/20261201/cpython-3.12.16%2B20261201-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz"
mkdir -p "$app/packages" \
    "$stage/usr/bin" \
    "$stage/usr/share/applications" \
    "$stage/usr/share/icons/hicolor/128x128/apps" \
    "$stage/usr/lib/udev/rules.d" \
    "$stage/DEBIAN"
if [ ! -s "$tarball" ]; then
    curl -fL --retry 3 -o "$tarball" "$url"
fi
echo "9c494efad4224aa6f6ed2e0083ff26abd2a743c6698451fd99758974b453a617  $tarball" | sha256sum -c -
tar -xzf "$tarball" -C "$app"
cp -a "$root/windows-app/adha_pro" "$app/"
find "$app/adha_pro" -type d -name __pycache__ -exec rm -rf {} +
for name in mediatek qualcomm samsung mtkclient; do
    cp -a "$root/windows-app/packages/$name" "$app/packages/"
done
# Use an isolated environment so Ubuntu's externally-managed Python policy
# does not block downloading the binary wheels used by the bundled runtime.
python3 -m venv "$wheels/build-venv"
"$wheels/build-venv/bin/python" -m pip download --dest "$wheels" \
    --python-version 3.12 --only-binary=:all: --platform manylinux2014_x86_64 \
    pillow psutil requests pyserial pyusb pycryptodome pycryptodomex colorama \
    customtkinter darkdetect packaging >/dev/null
python3 - "$wheels" "$app" <<'PY'
import sys, zipfile
from pathlib import Path
wheels, dest = Path(sys.argv[1]), Path(sys.argv[2])
for wheel in wheels.glob("*.whl"):
    with zipfile.ZipFile(wheel) as bundle:
        bundle.extractall(dest)
PY
cp "$root/windows-app/linux/sitecustomize.py" "$app/sitecustomize.py"
install -m 0755 "$root/windows-app/linux/adha-pro.sh" "$stage/usr/bin/adha-pro"
install -m 0644 "$root/windows-app/linux/adha-pro.desktop" "$stage/usr/share/applications/adha-pro.desktop"
install -m 0644 "$root/windows-app/linux/99-adha-android.rules" "$stage/usr/lib/udev/rules.d/99-adha-android.rules"
install -m 0644 "$root/windows-app/linux/control" "$stage/DEBIAN/control"
install -m 0755 "$root/windows-app/linux/postinst" "$stage/DEBIAN/postinst"
python3 - "$stage/usr/share/icons/hicolor/128x128/apps/adha-pro.png" <<'PY'
import struct, sys, zlib
from pathlib import Path
size = 128
rows = []
for y in range(size):
    row = bytearray([0])
    for x in range(size):
        edge = min(x, y, size - 1 - x, size - 1 - y)
        if edge < 10:
            row.extend((16, 18, 20, 0))
        else:
            row.extend((20, 115, 104, 255))
    rows.append(bytes(row))
raw = b"".join(rows)

def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
Path(sys.argv[1]).write_bytes(png)
PY
# Verify the bundled interpreter can import the GUI and its runtime dependencies.
PYTHONPATH="$app" PYTHONNOUSERSITE=1 \
    TCL_LIBRARY="$app/python/lib/tcl9.0" TK_LIBRARY="$app/python/lib/tk9.0" \
    LD_LIBRARY_PATH="$app/python/lib" \
    "$app/python/bin/python3" -c "import tkinter, customtkinter, PIL, psutil, requests; print('imports-ok', tkinter.TkVersion)"
mkdir -p "$root/public"
out="$root/public/adha-pro_1.9.0_amd64.deb"
dpkg-deb --root-owner-group -Zxz --build "$stage" "$out"
dpkg-deb -I "$out"
echo "wrote $out"
