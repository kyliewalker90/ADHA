"""Package the checked-out app with a private, relocatable Windows runtime."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
URL = ("https://github.com/astral-sh/python-build-standalone/releases/download/20261201/"
       "cpython-3.12.16%2B20261201-x86_64-pc-windows-msvc-install_only_stripped.tar.gz")
SHA256 = "952f83b16f7e8023bac5e1c48dba9e4c1b9a14d63341eb5433c05869093acb97"


def build(output):
    with tempfile.TemporaryDirectory(prefix="adha-") as path:
        stage = Path(path)
        archive = stage / "python.tar.gz"
        subprocess.run(
            ["curl", "-fL", "--retry", "5", "--retry-all-errors",
             "-o", str(archive), URL],
            check=True,
        )
        if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA256:
            raise ValueError("Unexpected Python runtime checksum")
        with tarfile.open(archive) as tar:
            tar.extractall(stage, filter="data")
        runtime = stage / "python"
        python = runtime / "python.exe"
        subprocess.run([python, "-I", "-m", "pip", "--isolated", "install", "--no-compile",
                        "--disable-pip-version-check", "--only-binary=:all:", "--require-hashes",
                        "-r", ROOT / "windows-runtime.lock"], check=True)
        subprocess.run([python, "-I", "-m", "pip", "check"], check=True)
        tracked = subprocess.check_output(
            ["git", "ls-files", "-z", "--", "adha_pro", "tests", "packages",
             "schema.sql", "setup_check.py", "requirements.txt", "windows-runtime.lock"],
            cwd=ROOT).decode().strip("\0").split("\0")
        with ZipFile(output, "w", ZIP_DEFLATED, compresslevel=6) as payload:
            for name in tracked:
                if "__pycache__" not in Path(name).parts and not name.endswith(".pyc"):
                    payload.write(ROOT / name, name)
            for file in runtime.rglob("*"):
                rel = file.relative_to(runtime)
                if not file.is_file() or "__pycache__" in rel.parts or rel.parts[0] == "Scripts":
                    continue
                payload.write(file, Path("runtime") / rel)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
