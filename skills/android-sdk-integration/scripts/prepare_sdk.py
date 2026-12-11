"""Resolve the latest official Git HEAD, read its online guides and export the SDK."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import quote
from zipfile import BadZipFile, ZipFile

REPO = "https://github.com/TeleMiniGame/OpenAPI-AndroidSDK"
URL = REPO + ".git"
CHINESE_GUIDES = ("docs/组件-安卓SDK接入文档 (4).md", "docs/游戏位-安卓SDK接入文档 (4).md")
ENGLISH_GUIDE = "docs/Game Slot Android SDK Integration Guide.md"
COMPONENTS = ("bigCard", "bigVideo", "threeCards", "gameCenter", "newGames",
              "randomGames", "historyGames", "longBanner", "gameFlow")
CLASSES = {name: name[0].upper() + name[1:] + "View" for name in COMPONENTS}
OUTPUT = Path("unite_sdk_lib/build/outputs/aar")


def run(args, cwd, timeout=180):
    # The official checkout and its Gradle build do not consume merchant configuration.
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith(("UNITE_", "MINIGAME_", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"))
           and k.upper() not in ("CLIENT_ID", "API_KEY", "SECRET_KEY")}
    env["GIT_TERMINAL_PROMPT"] = "0"
    result = subprocess.run(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            encoding="utf-8", errors="replace", timeout=timeout)
    if result.returncode:
        hints = ("SSL", "PKIX", "timed out", "Could not resolve", "Could not find",
                 "Minimum supported Gradle", "requires Java", "JAVA_HOME", "SDK location",
                 "license", "failed to find target", "unable to access", "not our ref",
                 "Unsupported class file", "Connection reset", "not found", "disk space")
        message = (result.stdout + result.stderr).lower()
        matches = [s for s in hints if s.lower() in message]
        phase = "git " + args[1] if args[0] == "git" else "Gradle :unite_sdk_lib:exportReleaseAar"
        raise RuntimeError(f"{phase} failed ({result.returncode}). " + ", ".join(matches))
    return result.stdout.strip()


def resolve(cache, offline):
    if offline:
        marker = cache / "last-success"
        if not marker.is_file():
            raise ValueError("No verified offline build. Run online once to populate this cache.")
        commit = marker.read_text(encoding="ascii").strip()
    else:
        ref = run(["git", "ls-remote", "--exit-code", URL, "HEAD"], Path.home())
        commit = ref.split("\t")[0] if ref.endswith("\tHEAD") else ""
    if not re.fullmatch("[0-9a-f]{40}", commit):
        raise ValueError("Invalid SDK revision")
    return commit


def checkout(src, commit):
    run(["git", "init", "-q"], src)
    run(["git", "remote", "add", "origin", URL], src)
    run(["git", "fetch", "--depth=1", "--no-tags", "origin", commit], src, 600)
    run(["git", "checkout", "--detach", "-q", "FETCH_HEAD"], src)
    check_source(src, commit)


def check_source(src, commit):
    if (not (src / ".git").is_dir()
            or run(["git", "remote", "get-url", "origin"], src) != URL
            or run(["git", "rev-parse", "HEAD"], src) != commit
            or run(["git", "status", "--porcelain", "--untracked-files=all"], src)):
        raise ValueError("Unexpected or modified SDK source. Use a fresh --cache-dir.")


def manual(src, commit, selected):
    # Both discovery and reads use the same SDK revision, even in a separate skill repository.
    tracked = set(run(["git", "ls-tree", "-rz", "--name-only", commit, "--", "docs"], src).split("\0"))
    chinese = next((path for path in CHINESE_GUIDES if path in tracked), None)
    paths = [path for path in (chinese, ENGLISH_GUIDE) if path and path in tracked]
    if len(paths) < 2:
        paths.append("README.md")
    paths.append("demo/README.md")
    parts = []
    links = []
    for path in paths:
        data = run(["git", "show", f"{commit}:{path}"], src)
        if not data:
            raise ValueError("Empty upstream guide: " + path)
        link = f"{REPO}/blob/{commit}/{quote(path)}"
        links.append(link)
        if path == "README.md":
            parts.append("Repository README (fallback for a missing integration guide at this revision).")
        parts.append(f"Source: {link}\n")
        for line in data.splitlines():
            if line.startswith("|") and any("| " + x + " |" in line for x in COMPONENTS if x not in selected):
                continue
            parts.append(line)
        parts.append("")
    return "\n".join(parts), links


def validate_aar(path):
    raw = path.read_bytes()
    with ZipFile(io.BytesIO(raw)) as aar:
        if "AndroidManifest.xml" not in aar.namelist() or aar.testzip():
            raise ValueError("Invalid Android archive")
        with ZipFile(io.BytesIO(aar.read("classes.jar"))) as jar:
            required = {"com/unite/sdk/GameSlotSdk.class"}
            required.update("com/unite/sdk/view/" + v + ".class" for v in CLASSES.values())
            if required.difference(jar.namelist()) or jar.testzip():
                raise ValueError("Incomplete SDK classes.jar")
    return hashlib.sha256(raw).hexdigest()


def release(src):
    candidates = [p for p in (src / OUTPUT).glob("*.aar")
                  if not p.name.endswith(("-release.aar", "-debug.aar"))]
    if len(candidates) != 1 or candidates[0].is_symlink():
        raise ValueError("Expected one exported release AAR. Check the upstream export task.")
    return candidates[0]


def build(src, commit):
    sdk = os.getenv("ANDROID_HOME") or os.getenv("ANDROID_SDK_ROOT")
    if not sdk or not (Path(sdk) / "platforms").is_dir():
        raise ValueError("Set ANDROID_HOME and install the compileSdk platform from the upstream build.")
    if not (shutil.which("java") or os.getenv("JAVA_HOME")):
        raise ValueError("Set JAVA_HOME or put the upstream project's required JDK on PATH.")
    for view in CLASSES.values():
        if not (src / "unite_sdk_lib/src/main/java/com/unite/sdk/view" / (view + ".kt")).is_file():
            raise ValueError("SDK API changed, review the latest source: " + view)
    wrapper = ["sh", "./gradlew"]
    if os.name == "nt":
        wrapper = [os.environ.get("COMSPEC", "cmd.exe"), "/d", "/c", r".\gradlew.bat"]
    run([*wrapper, ":unite_sdk_lib:exportReleaseAar", "--no-daemon", "--console=plain"], src, 1800)
    check_source(src, commit)
    return validate_aar(release(src))


def prepare(cache, args):
    commit = resolve(cache, args.offline)
    target = cache / commit
    hit = target.exists()
    if not hit:
        if args.offline:
            raise ValueError("Offline checkout missing")
        with tempfile.TemporaryDirectory(prefix="sdk-", dir=None if args.guide_only else cache) as work:
            stage = Path(work) / "payload"
            src = stage / "source"
            src.mkdir(parents=True)
            checkout(src, commit)
            text, _ = manual(src, commit, args.components)
            if args.guide_only:
                return text
            digest = build(src, commit)
            (stage / "build.json").write_text(json.dumps({"commit": commit, "sha256": digest}),
                                              encoding="utf-8")
            stage.rename(target)
    src = target / "source"
    check_source(src, commit)
    text, links = manual(src, commit, args.components)
    if args.guide_only:
        return text
    aar = release(src)
    digest = validate_aar(aar)
    if json.loads((target / "build.json").read_text(encoding="utf-8")) != {"commit": commit, "sha256": digest}:
        raise ValueError("Cached AAR checksum mismatch. Use a fresh --cache-dir.")
    if not args.offline:
        with tempfile.NamedTemporaryFile(mode="w", dir=cache, delete=False, encoding="ascii") as mark:
            mark.write(commit)
        os.replace(mark.name, cache / "last-success")
    if args.output_dir:
        dest = args.output_dir.expanduser().resolve() / aar.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if dest.exists():
            if hashlib.sha256(dest.read_bytes()).hexdigest() != digest:
                raise ValueError("Different AAR already exists. Destination was not changed.")
        else:
            with dest.open("xb") as output:
                output.write(aar.read_bytes())
        if validate_aar(dest) != digest:
            raise ValueError("Export verification failed")
        aar = dest
    return json.dumps({"version": "offline-cache" if args.offline else "latest",
                       "commit": commit, "guides": links,
                       "repository": URL, "source": str(src), "cache_hit": hit,
                       "aar": str(aar), "sha256": digest, "components": args.components}, indent=2)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--components", nargs="+", choices=COMPONENTS, default=COMPONENTS)
    parser.add_argument("--guide-only", action="store_true", help="Read official online guides without building")
    parser.add_argument("--cache-dir", type=Path, default=Path.home() / ".cache/teleminigame/android")
    parser.add_argument("--offline", action="store_true", help="Use the last completed online build only")
    parser.add_argument("--output-dir", type=Path, help="Export to the selected module's library directory")
    args = parser.parse_args()
    if args.guide_only and args.output_dir:
        parser.error("--guide-only cannot export an AAR")
    cache = args.cache_dir.expanduser().resolve()
    if not args.offline and not args.guide_only:
        cache.mkdir(parents=True, exist_ok=True)
    sys.stdout.buffer.write((prepare(cache, args) + "\n").encode("utf-8"))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, RuntimeError, KeyError, BadZipFile, subprocess.TimeoutExpired) as exc:
        sys.exit(f"SDK preparation failed: {exc}")
