"""Read-only Android source inventory. Output locations and known API names, never line contents."""
import argparse
import os
import re
from pathlib import Path


VIEWS = (
    "BigCardView", "ThreeCardsView", "BigVideoView", "GameCenterView",
    "NewGamesView", "GameFlowView", "RandomGamesView", "HistoryGamesView", "LongBannerView",
)
CALLS = (
    "GameSlotSdk", "GameSlotConfig", "initForNewIntegration", "setSlotListener",
    "loadSlot", "slotId", "GameCenterEntry", "setMIconEnabled", "AndroidView",
)
SYMBOLS = re.compile(r"\b(?:" + "|".join(VIEWS + CALLS) + r")\b")
SKIP = {".git", ".gradle", ".idea", ".kotlin", "build", "out", "node_modules", "backup"}
BUILD_FILES = {"settings.gradle", "settings.gradle.kts", "build.gradle", "build.gradle.kts"}


def inventory(root):
    for directory, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP and not Path(directory, d).is_symlink())
        for name in sorted(names):
            path = Path(directory, name)
            if path.is_symlink():
                continue
            location = path.relative_to(root).as_posix()
            if (name in BUILD_FILES or name == "AndroidManifest.xml"
                    or name.endswith((".versions.toml", ".aar"))):
                print(f"inspect\t{location}")
            if path.suffix not in {".kt", ".java", ".xml", ".kts", ".gradle"}:
                continue
            try:
                with path.open(encoding="utf-8-sig", errors="replace") as source:
                    for number, line in enumerate(source, 1):
                        hits = sorted(set(SYMBOLS.findall(line)))
                        if hits:
                            print(f"symbol\t{location}:{number}\t{', '.join(hits)}")
            except OSError as exc:
                print(f"unreadable\t{location}\t{type(exc).__name__}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="merchant Android project directory")
    root = parser.parse_args().project.resolve()
    if not root.is_dir():
        parser.error("project must be an existing directory")
    inventory(root)


if __name__ == "__main__":
    main()
