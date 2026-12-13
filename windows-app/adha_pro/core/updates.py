"""Manual update checks. Only navigate to fixed project pages."""
import json
import re
import sys
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from adha_pro import __version__

REPO = "kyliewalker90/ADHA"
BRANCH = "windows/portable-storage-1.4"
PROJECT = "https://github.com/" + REPO
RELEASES = "https://api.github.com/repos/" + REPO + "/releases?per_page=100"
SOURCE = f"https://raw.githubusercontent.com/{REPO}/refs/heads/{BRANCH}/windows-app/adha_pro/__init__.py"

def fetch(url):
    req = Request(url, headers={"User-Agent":"ADHA-Pro-Update-Check"})
    with urlopen(req, timeout=8) as response:
        return response.read(4000000).decode("utf-8")

def version(text):
    if not isinstance(text,str) or not re.fullmatch(r"v?\d{1,6}\.\d{1,6}\.\d{1,6}",text):
        return None
    return tuple(map(int,text.lstrip("v").split(".")))

def check(read=fetch, current=__version__, windows=sys.platform=="win32"):
    try:
        data = json.loads(read(RELEASES))
        if not isinstance(data,list):
            raise ValueError()
        candidates = []
        for item in data:
            tag = item.get("tag_name")
            parsed = version(tag)
            if not parsed or item.get("draft") or item.get("prerelease"):
                continue
            suffix = ".exe" if windows else ".deb"
            if any(asset.get("name","").lower().endswith(suffix) and asset.get("state") == "uploaded"
                   for asset in item.get("assets",[])):
                candidates.append((parsed,tag))
        installed = version(current)
        if candidates:
            latest, tag = max(candidates)
            if latest > installed:
                return f"ADHA Pro {tag.lstrip('v')} is available. Review the release notes and installer on GitHub.", PROJECT+"/releases/tag/"+tag
        if windows:
            match = re.search(r'''(?m)^__version__\s*=\s*["']([\d.]+)["']''',read(SOURCE))
            if not match or not version(match[1]):
                raise ValueError()
            if version(match[1]) > installed:
                return f"Source version {match[1]} is newer. No newer Windows installer is published on GitHub yet.", PROJECT+"/releases"
        return ("No newer installer is available." if candidates else "No stable installer has been published on GitHub for this platform yet."), None
    except HTTPError as exc:
        if exc.code in (403,429):
            return "GitHub limited update checks. Try again later.", None
        return f"GitHub returned HTTP {exc.code}. Try again later.", None
    except OSError:
        return "Could not reach GitHub. Check your connection and try again.", None
    except (ValueError, TypeError, AttributeError):
        return "Could not verify the update information. Try again later.", None
