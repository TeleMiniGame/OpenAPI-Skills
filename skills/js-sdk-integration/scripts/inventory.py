"""Bounded, read-only website inventory. Only relative paths and matched categories."""
import argparse
import json
import os
from pathlib import Path
import re
import stat

from runtime_files import FILES, MAX_BYTES

SKIP = set("node_modules vendor dist build out coverage target cache logs uploads data storage db "
           "backups private secrets fixtures __pycache__ tmp venv users media".split())
STACK = {"react", "react-dom", "vue", "next", "nuxt", "vite", "astro", "svelte"}
CHECKS = {
    "initialize": r"\bcreateMiniGame\s*\(",
    "launch": r"\bmountLaunch\s*\(",
    "events": r"autoReport|onEvent|/api/wy/report/",
    "dispose": r"\.destroy\s*\(",
    "csp": r"Content-Security-Policy|connect-src|frame-src",
    "config": r"import\.meta\.env|process\.env|useRuntimeConfig|MINIGAME_|runtimeConfig",
    "module": r"minigame\.js|OpenAPI-JS-SDK",
    "route": r"createRouter|<Route\b|router\.|createBrowserRouter",
}
for component in "bigCard bigVideo threeCards gameCenter newGames historyGames longBanner gameFlow".split():
    CHECKS[component] = r"\." + component + r"\s*\("


def linked(p):
    return p.is_symlink() or bool(getattr(p.lstat(), "st_file_attributes", 0) & 1024)


def asset_issue(path):
    try:
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 1024:
            return "link"
        if not stat.S_ISREG(info.st_mode):
            return "not_regular"
        if info.st_size > MAX_BYTES:
            return "oversized"
        with path.open("rb") as stream:
            return None if stream.read(1) else "empty"
    except OSError:
        return "unreadable"


def inspect_runtime(directory, names):
    present = FILES.intersection(names)
    branded = any(n.startswith(("minigame-", "mg-corner", "minis-duo")) for n in present)
    if "minigame.js" not in present and not (branded and len(present) >= 2):
        return None
    missing = sorted(FILES - present)
    invalid = {}
    for name in sorted(present):
        issue = asset_issue(directory / name)
        if issue:
            invalid[name] = issue
    layout = "standard" if not missing else "partial_or_legacy"
    return dict(layout=layout, structure_only=True, missing=missing, invalid=invalid,
                next_step="prepare_sdk.py --check")


def scan(root):
    if not root.is_dir() or linked(root):
        raise ValueError()
    hits, stack, risks = {}, set(), set()
    runtime_checks = {}
    count, budget = 0, 12_000_000

    def add(key, path):
        group = hits.setdefault(key, [])
        if len(group) < 40:
            group.append(path.relative_to(root).as_posix())
        else:
            risks.add("partial")

    for base, dirs, files in os.walk(root, onerror=lambda e: risks.add("partial")):
        d = Path(base)
        relative = d.relative_to(root).as_posix()
        names = set(dirs).union(files)
        if len(runtime_checks) >= 40:
            risks.add("partial")
            break
        sdk = inspect_runtime(d, names)
        if sdk:
            add("runtime", d)
            runtime_checks[relative] = sdk
            if sdk["missing"] or sdk["invalid"]:
                risks.add("check_runtime_files")
            dirs[:] = [n for n in dirs if n not in FILES]
        if any(re.fullmatch(r"minigame[.-][\w.-]+\.m?js", n, re.I) for n in files):
            add("custom_build", d)
            risks.add("review_custom_build")
        dirs[:] = sorted(n for n in dirs if not n.startswith(".") and n.lower() not in SKIP
                         and not linked(d / n))
        if len(d.relative_to(root).parts) >= 9 and dirs:
            dirs.clear()
            risks.add("partial")
        if d.name in {"public", "static", "assets", "pages", "routes", "views", "templates", "app"}:
            add("directories", d)
        for name in sorted(files):
            p = d / name
            if name in {"AGENTS.md", "CLAUDE.md", "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
                        "bun.lock", "bun.lockb", ".env", ".env.local", "minigame.env"}:
                add("markers", p)
                continue
            if (sdk and name in FILES
                    or name.startswith(".") or re.search(r"secret|password|credential|private|token|\.min\.", name, re.I)):
                continue
            if name != "package.json" and p.suffix.lower() not in {
                    ".js", ".ts", ".mjs", ".jsx", ".tsx", ".vue", ".html", ".htm", ".php", ".jinja",
                    ".twig", ".ejs", ".erb", ".astro", ".css", ".scss", ".svelte", ".hbs"}:
                continue
            count += 1
            if count > 2500 or budget <= 0:
                dirs.clear()
                risks.add("partial")
                break
            if linked(p) or not p.is_file() or p.stat().st_size > 400000:
                risks.add("partial")
                continue
            payload = p.read_bytes()
            budget -= len(payload)
            text = payload.decode("utf-8-sig", errors="replace")
            if not sdk and "createMiniGame" in text and "mountLaunch" in text:
                add("custom_build_or_wrapper", p)
                risks.add("review_custom_build")
            if re.fullmatch(r"(site|config|settings|environment|env|runtime-config|mini[-_]?game[-_.]?config)\.(m?[jt]s)", name, re.I):
                add("config_module", p)
            if name == "package.json":
                add("manifest", p)
                try:
                    obj = json.loads(text)
                    for k in ("dependencies", "devDependencies"):
                        stack.update(STACK.intersection(obj.get(k, {})))
                except (ValueError, TypeError, AttributeError):
                    risks.add("invalid_manifest")
                continue
            if p.suffix in (".html", ".htm"):
                stack.add("html")
            if re.search(r"^(index|home|app|main|page|layout|router|routes|global[s]?|(?:vite|nuxt|next)\.config)\.", name, re.I):
                add("entry", p)
            for key, rx in CHECKS.items():
                if re.search(rx, text, re.I):
                    add(key, p)
    if len(hits.get("initialize", [])) > 1:
        risks.add("check_duplicate_initialization")
    return {"stack": sorted(stack), "candidates": hits, "runtime_checks": runtime_checks, "review": sorted(risks)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path)
    try:
        print(json.dumps(scan(parser.parse_args().project)))
    except (OSError, ValueError):
        print('{"error":"unreadable_project"}')
        raise SystemExit(2)
