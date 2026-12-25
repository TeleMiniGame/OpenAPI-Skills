"""Resolve one official revision or inspect an explicit local SDK. No in-place updates."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import tempfile

from runtime_files import FILES, MAX_BYTES

ORIGIN = "https://github.com/TeleMiniGame/OpenAPI-JS-SDK.git"
DOCS = ["README.md", "README.zh-CN.md", "package.json"]
SHA = r"[0-9a-f]{40}"


class Problem(Exception):
    pass


def require(ok, code):
    if not ok:
        raise Problem(code)


def git(root, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="Never", GIT_NO_LAZY_FETCH="1",
               GIT_OPTIONAL_LOCKS="0", GIT_ALLOW_PROTOCOL="https")
    result = subprocess.run(["git", "-c", "core.fsmonitor=false", "-c", "http.followRedirects=false",
                             "-C", str(root), *args], env=env, capture_output=True, timeout=60)
    require(result.returncode == 0, "git_unavailable_or_revision_missing")
    return result.stdout


def plain(p):
    try:
        s = p.lstat()
    except FileNotFoundError:
        return False
    require(not stat.S_ISLNK(s.st_mode) and not getattr(s, "st_file_attributes", 0) & 1024,
            "link_or_junction")
    require(stat.S_ISREG(s.st_mode) or stat.S_ISDIR(s.st_mode), "special_file")
    return True


def runtime(folder):
    require(plain(folder) and folder.is_dir(), "missing_runtime")
    result = {}
    for p in folder.iterdir():
        require(p.name in FILES, "unexpected_runtime_file")
        require(plain(p) and p.is_file() and 0 < p.stat().st_size <= MAX_BYTES, "invalid_asset")
        result[p.name] = p.read_bytes()
    return result


def official(cache, version):
    git(cache, "init", "-q", "--template=")
    if version == "latest":
        response = git(cache, "ls-remote", "--symref", ORIGIN, "HEAD").decode()
        match = re.search(r"ref: refs/heads/([^\s]+)\s+HEAD", response)
        require(match, "default_branch_unknown")
        branch = match[1]
        tip = re.search(r"(?m)^(" + SHA + r")\s+HEAD$", response)
        require(tip, "head_unknown")
        revision = tip[1]
    elif re.fullmatch(SHA, version):
        branch, revision = None, version
    else:
        require(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._/-]{0,119}", version)
                and ".." not in version, "invalid_version")
        branch, revision = None, "refs/tags/" + version
    git(cache, "fetch", "-q", "--depth=1", "--no-tags", ORIGIN, revision)
    commit = git(cache, "rev-parse", "--verify", "FETCH_HEAD^{commit}").decode().strip()
    require(re.fullmatch(SHA, commit) and (revision.startswith("refs/") or commit == revision),
            "commit_mismatch")
    paths = git(cache, "ls-tree", "-r", "-z", commit, "--", "src", *DOCS).decode().split("\0")
    blobs = {}
    for entry in filter(None, paths):
        meta, name = entry.split("\t", 1)
        require(meta.startswith("100644 blob ") and
                (name in DOCS or name in {"src/" + f for f in FILES}), "review_new_manifest")
        blobs[name] = git(cache, "cat-file", "blob", meta.split()[-1])
    require(all(blobs.get(name) for name in DOCS), "missing_guides")
    return commit, branch, {n[4:]: b for n, b in blobs.items() if n.startswith("src/")}, DOCS


def local(path, version):
    root = path.absolute()
    require(plain(root) and root.is_dir(), "local_source_missing")
    folder = root / "src" if plain(root / "src") else root
    files = runtime(folder)
    guides = [n for n in DOCS if plain(root / n) and (root / n).is_file()]
    commit = None
    if folder != root and (root / ".git").exists() and shutil.which("git"):
        head = git(root, "rev-parse", "--verify", "HEAD").decode().strip()
        names = set(git(root, "ls-tree", "-r", "--name-only", head, "--", "src").decode().splitlines())
        if (names == {"src/" + f for f in files} and len(guides) == len(DOCS)
                and all(git(root, "cat-file", "blob", head + ":" + n) == data for n, data in
                        [("src/" + f, b) for f, b in files.items()] +
                        [(n, (root / n).read_bytes()) for n in guides])):
            commit = head
    require(version == "latest" or version == commit, "local_revision_unverified")
    return commit, None, files, guides


def destination(project, name):
    root = project.resolve(strict=True)
    parts = Path(name).parts
    require(root.is_dir() and parts and not Path(name).anchor and all(
        re.fullmatch(r"[\w@. -]+", part) and part.strip() == part and not part.endswith(".") and
        part.lower() not in {".git", ".env", "node_modules", ".ssh"} and
        not re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", part)
        for part in parts), "unsafe_target")
    p = root
    for part in parts:
        p = p / part
        if plain(p):
            require(p.is_dir(), "target_not_directory")
    require(root in p.resolve().parents, "outside_project")
    return p


def install(target, files):
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix=".mg-stage-") as tmp:
        stage = Path(tmp) / "src"
        stage.mkdir()
        for name, data in files.items():
            (stage / name).write_bytes(data)
        require(runtime(stage) == files, "failed_copy")
        require(not plain(target), "target_appeared")
        stage.rename(target)


def prepare(args):
    if args.local:
        commit, branch, files, guides = local(args.local, args.version)
    else:
        require(not args.offline, "offline_requires_local")
        with tempfile.TemporaryDirectory(prefix="mg-sdk-") as tmp:
            commit, branch, files, guides = official(tmp, args.version)
    require(set(files) == FILES and all(files.values()), "incomplete_runtime")
    require(all(x in files["minigame.js"] for x in [b"export function createMiniGame(",
                                                    b"export async function mountLaunch("]), "api_mismatch")
    report = dict(source="local" if args.local else "official", commit=commit, branch=branch,
                  guides=guides, files=len(files), status="inspected",
                  digest=hashlib.sha256(b"".join(n.encode() + hashlib.sha256(files[n]).digest()
                                                  for n in sorted(files))).hexdigest())
    if commit and not args.local:
        report["revision_url"] = ORIGIN[:-4] + "/tree/" + commit
    if args.target:
        target = destination(args.project, args.target)
        if plain(target):
            actual = runtime(target)
            report["different"] = sorted(n for n in FILES if actual.get(n) != files[n])
            report["status"] = "different" if report["different"] else "identical"
        elif args.install:
            install(target, files)
            report["status"] = "installed"
        else:
            report["status"] = "absent"
    else:
        require(not args.install, "target_required")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--target", help="New relative directory for runtime files")
    parser.add_argument("--local", type=Path, help="Trusted repository or runtime directory")
    parser.add_argument("--version", default="latest", help="latest, exact tag or full commit")
    parser.add_argument("--offline", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--install", action="store_true")
    mode.add_argument("--check", "--guide-only", action="store_true")
    args = parser.parse_args()
    try:
        report = prepare(args)
        print(json.dumps(report))
        return 1 if report["status"] == "different" else 0
    except Problem as exc:
        print(json.dumps({"error": str(exc)}))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        print(json.dumps({"error": "source_network_or_filesystem_unavailable"}))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
