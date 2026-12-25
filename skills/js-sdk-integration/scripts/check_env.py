"""Check a local UTF-8 KEY=value file without printing values or evaluating code."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess

COMPONENTS = "bigCard bigVideo threeCards gameCenter newGames historyGames longBanner gameFlow".split()
CORE = ["MINIGAME_" + k for k in ("ENVIRONMENT", "CLIENT_ID", "API_KEY")]
OPTIONAL = ["MINIGAME_" + k for k in
            ("USER_ID", "SITE_ID", "COUNTRY", "LANGUAGE", "UI_LANGUAGE", "AUTO_REPORT")]


def slot(name):
    return "MINIGAME_" + re.sub("([A-Z])", r"_\1", name).upper() + "_SLOT_ID"


def git_state(path):
    def run(*args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_OPTIONAL_LOCKS="0")
        if args[0] == "ls-files":
            env["GIT_LITERAL_PATHSPECS"] = "1"
        return subprocess.run(["git", "-c", "core.fsmonitor=false", "-C", str(path.parent), *args],
                              env=env, capture_output=True, timeout=6).returncode
    try:
        tracked = run("ls-files", "--error-unmatch", "--", path.name)
        if tracked == 0:
            return "tracked"
        if tracked == 1:
            return {0: "ignored", 1: "unignored"}.get(run("check-ignore", "--", path.name), "unknown")
    except (OSError, subprocess.SubprocessError):
        pass
    return "unknown"


# Only whole-value references for unbraced syntax. Embedded dollar signs can be literal.
IDENTIFIER = r"[A-Za-z_][A-Za-z0-9_]*"
REFERENCE = re.compile(r"\$" + IDENTIFIER + r"|%" + IDENTIFIER + r"%|\{\{\s*" + IDENTIFIER + r"\s*\}\}")


def read_fields(path, selected):
    """Require KEY=value syntax throughout, then validate only fields used by this request."""
    data = {}
    invalid = set()
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        name, sep, value = raw.partition("=")
        name = name.strip()
        if not sep or not re.fullmatch("[A-Za-z_][A-Za-z0-9_]*", name):
            return None, None
        if name not in selected:
            continue
        if name in data:
            invalid.add(name)
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if value and (value != value.strip() or value[0] in "\"'" or value[-1] in "\"'"
                      or REFERENCE.fullmatch(value)
                      or re.search(r"\$\{|\$\(|\x60|\s+#", value)
                      or re.fullmatch(r"(?i)(your[_ -].*|replace.*|changeme|example.*|sample.*|"
                                      r"placeholder.*|xxx+|<.*>|\*+|请填写.*|待填写.*|填入.*|这里填写.*)", value)):
            invalid.add(name)
        data[name] = value
    return data, invalid


def check(path, requested):
    required = list(CORE)
    for spec in requested:
        component, sep, alias = spec.partition(":")
        if component not in COMPONENTS or (sep and not re.fullmatch("[A-Z][A-Z0-9_]{0,47}", alias)):
            return {"error": "invalid_component_or_alias"}, 2
        key = slot(component) + ("__" + alias if sep else "")
        if key in required:
            return {"error": "duplicate_instance"}, 2
        required.append(key)
    if not path.exists():
        return {"missing": required, "error": "file_missing"}, 1
    if not path.is_file() or path.is_symlink() or path.stat().st_size > 262144:
        return {"error": "unsafe_or_large_file"}, 2
    data, invalid = read_fields(path, set(required).union(OPTIONAL))
    if data is None:
        return {"error": "unsupported_syntax"}, 2
    if data.get(CORE[0]) and data[CORE[0]] not in ("test", "prod"):
        invalid.add(CORE[0])
    if data.get("MINIGAME_AUTO_REPORT") and data["MINIGAME_AUTO_REPORT"] not in ("true", "false"):
        invalid.add("MINIGAME_AUTO_REPORT")
    if data.get("MINIGAME_UI_LANGUAGE") and data["MINIGAME_UI_LANGUAGE"] not in ("zh", "en"):
        invalid.add("MINIGAME_UI_LANGUAGE")
    used = {}
    for name in required[3:]:
        value = data.get(name)
        if value:
            if value in used:
                invalid.update([name, used[value]])
            used[value] = name
    missing = [k for k in required if not data.get(k)]
    state = git_state(path.absolute())
    code = 1 if invalid or missing or state in ("tracked", "unignored") else 2 if state == "unknown" else 0
    return {"git": state, "missing": missing, "invalid": sorted(invalid),
            "present": [k for k in required if data.get(k)]}, code


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path)
    p.add_argument("--components", nargs="+", default=[])
    args = p.parse_args()
    try:
        report, code = check(args.file, args.components)
    except (OSError, ValueError):
        report, code = {"error": "unreadable"}, 2
    print(json.dumps(dict(report, ready=code == 0)))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
