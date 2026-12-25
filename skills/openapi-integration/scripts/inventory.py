"""Read-only source inventory. Emit relative locations and fixed labels only."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import sys

SKIP = {".git", "vendor", "node_modules", "dist", "build", "out", ".idea", ".gradle",
        ".venv", "venv", "pods", "deriveddata", ".next", ".swiftpm", ".build", ".cache",
        "coverage", "target", ".dart_tool", "__pycache__", ".nuxt", "generated"}
FILES = {"package.json", "pubspec.yaml", "settings.gradle", "settings.gradle.kts",
         "AndroidManifest.xml", "build.gradle", "build.gradle.kts", "Package.swift",
         "Podfile", "Info.plist", "composer.json", "go.mod", "pyproject.toml",
         "requirements.txt", "pom.xml", "minigame.env", "minigame.env.sample"}
EXTENSIONS = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".svelte", ".vue", ".html",
              ".kt", ".kts", ".xml", ".java", ".swift", ".m", ".mm", ".dart", ".php",
              ".go", ".py", ".cs", ".rb", ".gradle"}
SYMBOLS = re.compile(r"\b(?:createMiniGame|GameSlotSdk|autoReport|signSlot|signEvent|"
                     r"IntersectionObserver|WKWebView|WebView|SwiftUI|UIKit|Composable|"
                     r"ReactDOM|createApp|Flutter|bigCard|threeCards|bigVideo|gameCenter|"
                     r"longBanner|gameFlow|randomGames|newGames|historyGames)\b")
MARKERS = {"slot-http": "/openapi/v4/game/slot", "events-http": "/api/wy/report/",
           "client-header": "x-md-global-cid", "web-crypto": "crypto.subtle",
           "digest": "sha256", "configuration": "UNITE_", "react": "from 'react'",
           "react-native": "react-native", "vue": "from 'vue'"}


def linked(path):
    if path.is_symlink():
        return True
    # Path.is_junction is unavailable on Python 3.10 and 3.11.
    if os.name == "nt":
        try:
            return bool(path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT)
        except OSError:
            return True
    return False


def inventory(root):
    incomplete = False

    def unreadable(_):
        nonlocal incomplete
        incomplete = True

    for folder, dirs, files in os.walk(root, onerror=unreadable):
        dirs[:] = sorted(d for d in dirs if d.lower() not in SKIP and not linked(Path(folder, d)))
        for name in sorted(files):
            path = Path(folder, name)
            if linked(path) or not path.is_file():
                continue
            loc = path.relative_to(root).as_posix()
            if name in FILES or name.endswith((".xcodeproj", ".pbxproj", ".aar")):
                print(json.dumps({"file": loc, "kind": "inspect"}))
            if path.suffix.lower() not in EXTENSIONS or name.startswith(".env"):
                continue
            try:
                with path.open("rb") as source:
                    raw = source.read(1024 * 1024 + 1)
            except OSError:
                incomplete = True
                print(json.dumps({"file": loc, "kind": "unreadable"}))
                continue
            if len(raw) > 1024 * 1024 or b"\0" in raw:
                print(json.dumps({"file": loc, "kind": "skipped-large-or-binary"}))
                continue
            text = raw.decode("utf-8-sig", "replace")
            if re.search(r"(?i)(?:^|/)(?:tests?|spec)(?:/|$)|(?:test|spec)\.", loc):
                print(json.dumps({"file": loc, "kind": "test"}))
            for line_no, line in enumerate(text.splitlines(), 1):
                hits = set(SYMBOLS.findall(line))
                hits.update(label for label, token in MARKERS.items() if token in line)
                if hits:
                    print(json.dumps({"file": loc, "line": line_no, "symbols": sorted(hits)}))
    return int(incomplete)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    project = parser.parse_args().project
    if not project.is_dir():
        parser.error("Choose an existing project directory")
    sys.exit(inventory(project))
