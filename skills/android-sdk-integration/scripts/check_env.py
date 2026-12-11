"""Check project-local minigame.env without emitting its values or evaluating shell syntax."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

SLOTS = {"bigCard": "BIG_CARD", "threeCards": "THREE_CARDS", "bigVideo": "BIG_VIDEO",
         "gameCenter": "HALL", "newGames": "NEW_GAMES", "gameFlow": "GAME_FLOW",
         "randomGames": "RANDOM_GAMES", "historyGames": "HISTORY_GAMES", "longBanner": "LONG_BANNER"}
PAIR = ("UNITE_CLIENT_ID", "UNITE_SECRET_KEY")
ENV = "UNITE_ENVIRONMENT"
SAMPLE = Path(__file__).resolve().parents[1] / "assets/minigame.env.sample"


def slot_key(component):
    name, sep, suffix = component.partition(":")
    if name not in SLOTS or (sep and not re.fullmatch("[A-Z][A-Z0-9_]{0,47}", suffix)):
        raise ValueError("Invalid component or placement alias")
    return "UNITE_" + SLOTS[name] + "_SLOT_ID" + ("__" + suffix if sep else "")


def init_sample(root):
    sample = root / "minigame.env.sample"
    ignore = root / ".gitignore"
    if ignore.is_symlink() or sample.is_symlink():
        raise ValueError("Refusing to edit linked files")
    if not sample.exists():
        with sample.open("xb") as f:
            f.write(SAMPLE.read_bytes())
    current = ignore.read_bytes() if ignore.exists() else b""
    if b"/minigame.env" not in current.splitlines():
        with ignore.open("ab") as f:
            f.write((b"\n" if current and not current.endswith(b"\n") else b"") + b"/minigame.env\n")


def git_status(root):
    # Probe the target project's actual index, even when invoked from a Git hook.
    env = dict(os.environ, LC_ALL="C", LANGUAGE="C")
    for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_CEILING_DIRECTORIES"):
        env.pop(key, None)

    def run(*args):
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, timeout=10, env=env)
    try:
        probe = run("rev-parse", "--is-inside-work-tree")
        if probe.returncode or probe.stdout.strip() != b"true":
            if probe.returncode == 128 and probe.stderr.startswith(b"fatal: not a git repository (or any"):
                # A broken or inaccessible worktree must not get the non-Git exemption.
                for parent in (root, *root.parents):
                    try:
                        (parent / ".git").lstat()
                    except FileNotFoundError:
                        continue
                    return "unknown"
                return "outside-repo"
            return "unknown"
        index = run("ls-files", "--cached", "-z", "--", "minigame.env")
        if index.returncode:
            return "unknown"
        if index.stdout:
            return "tracked"
        code = run("check-ignore", "-q", "--", "minigame.env").returncode
        return {0: "ignored", 1: "not-ignored"}.get(code, "unknown")
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"


PROTECTION = {"ignored": "protected", "outside-repo": "not-applicable", "tracked": "unprotected",
              "not-ignored": "unprotected", "unknown": "unknown"}
GIT_ACTION = {
    "tracked": "Add /minigame.env to the project .gitignore. Review staged/committed exposure, rotate exposed keys, and have the owner remove the file from the index (git rm --cached -- minigame.env). Recheck.",
    "not-ignored": "Run --init or add /minigame.env to the project .gitignore after any overriding rule. Verify with git check-ignore -q -- minigame.env and rerun the checker.",
    "unknown": "Verify Git is installed and can read the target worktree, index and ignore rules. Resolve access or repository errors and rerun the checker.",
}


def check(root, components, init=False):
    required = [*PAIR, *(slot_key(c) for c in components)]
    if not root.is_dir():
        raise ValueError("Missing project directory")
    path = root / "minigame.env"
    if path.is_symlink() or (path.exists() and not path.is_file()):
        raise ValueError("Expected a regular minigame.env")
    if init:
        init_sample(root)
    git = git_status(root)
    present = set()
    seen = set()
    malformed = []
    if path.is_file():
        for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            key, sep, value = line.partition("=")
            key, value = key.strip(), value.strip()
            if not sep or not re.fullmatch("[A-Za-z_][A-Za-z0-9_]*", key) or key in seen:
                malformed.append(number)
                continue
            seen.add(key)
            if key not in required and key != ENV:
                continue
            if not value:
                continue
            if (value.startswith(("'", '"', "\x60", "$", "<", "YOUR_")) or any(c.isspace() for c in value)
                    or (key == "UNITE_CLIENT_ID" and not re.fullmatch(r"[0-9]+", value))
                    or (key == ENV and value not in ("DEV", "PROD"))):
                malformed.append(number)
                continue
            present.add(key)
    missing = [key for key in dict.fromkeys(required) if key not in present]
    fields_ready = not missing and not malformed
    protection = PROTECTION[git]
    ready = fields_ready and protection in ("protected", "not-applicable")
    return {"file": "minigame.env", "exists": path.is_file(), "git": git,
            "missing": missing, "invalid_lines": malformed, "fields_ready": fields_ready,
            "protection": protection, "git_action": GIT_ACTION.get(git), "ready": ready}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    parser.add_argument("--components", nargs="+", default=[], help="bigCard or bigCard:HOME")
    parser.add_argument("--init", action="store_true", help="Add blank sample and local Git ignore rule only")
    args = parser.parse_args()
    try:
        result = check(args.project.resolve(), args.components, args.init)
    except (OSError, ValueError):
        sys.exit("Cannot check configuration. Check project path, placement names and UTF-8 format.")
    print(json.dumps(result))
    return 0 if result["ready"] else 2


if __name__ == "__main__":
    sys.exit(main())
