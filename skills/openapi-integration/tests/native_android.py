"""Run the shared vectors and Java transport against loopback. No merchant configuration."""
import argparse
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import subprocess
import tempfile
import threading
import time
from urllib.parse import parse_qsl, urlsplit

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "assets" / "android"
VECTORS = ROOT / "assets" / "fixtures" / "signatures.json"
SLOT = "demo +/测试&"
SLOT_PATH = "/openapi/v4/game/slot"
EXPECTED = [("GET", SLOT_PATH), ("POST", "/api/wy/report/show"),
            ("POST", "/api/wy/report/click")] + [("GET", SLOT_PATH)] * 3


def require(condition):
    if not condition:
        raise ValueError("check failed")


def encode(value):
    if value is None:
        return "-"
    return base64.b64encode(str(value).encode()).decode("ascii")


def vectors():
    rows = []
    for item in json.loads(VECTORS.read_text(encoding="utf-8")):
        row = [str(item["ts"]), item["expected"], encode(item["api_key"])]
        for name, value in item["params"].items():
            row.extend([name, encode(value)])
        rows.append("\t".join(row))
    return rows


class Receiver(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def verify(self):
        target = urlsplit(self.path)
        method = self.command
        index = len(self.server.calls)
        require((method, target.path) == EXPECTED[index])
        pairs = parse_qsl(target.query, keep_blank_values=True)
        fields = {"slot_id": SLOT}
        if method == "GET":
            require(pairs == list(fields.items()))
        else:
            fields.update(session_id="fixture", content_ids="game_center")
            require(not pairs and self.headers.get_content_type() == "application/json")
            length = int(self.headers["Content-Length"])
            require(0 < length <= 4096 and json.loads(self.rfile.read(length)) == fields)
        require("fixture-only" not in str(self.headers) and "api_key" not in self.headers)
        require(self.headers["x-md-global-cid"] == "9007199254740993123")
        timestamp = self.headers["ts"]
        require(timestamp.isdecimal() and abs(int(timestamp) - time.time()) < 60)
        fields["ts"] = timestamp
        raw = "&".join(f"{name}={value}" for name, value in sorted(fields.items()))
        require(self.headers["sign"] == hashlib.sha256(("fixture-only" + raw).encode()).hexdigest())
        self.server.calls.append((method, target.path))
        if index == 3:
            return 302, b""
        if index == 4:
            return 500, b""
        if index == 5:
            return 200, b"x" * 131073
        data = ({"hall_url": "https://example.invalid/entry?source=demo", "items": [],
                 "total": 0, "request_id": "fixture"} if method == "GET" else {"received": 1})
        return 200, json.dumps({"code": 200, "data": data}, separators=(",", ":")).encode()

    def do_GET(self):
        try:
            status, body = self.verify()
        except Exception:
            self.server.invalid = True
            status, body = 400, b""
        self.send_response(status)
        if status == 302:
            self.send_header("Location", "/must-never-follow")
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_POST = do_GET


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--android-jar", type=Path, help="Optional local platform android.jar")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="native checks ") as tmp:
        compile_java = ["javac", "--release", "8", "-encoding", "UTF-8", "-Xlint:all", "-d", tmp]
        stage = "JDK compile"
        try:
            subprocess.run(compile_java + [str(SRC / "HallClient.java"),
                           str(ROOT / "tests" / "native" / "HallClientTest.java")],
                           check=True, timeout=60, capture_output=True)
            stage = "transport"
            rows = vectors()
            with HTTPServer(("127.0.0.1", 0), Receiver) as server:
                server.calls, server.invalid = [], False
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    subprocess.run(["java", "-cp", tmp, "example.minigame.HallClientTest",
                                    str(server.server_port)], check=True, timeout=35,
                                   capture_output=True, input="\n".join(rows).encode())
                finally:
                    server.shutdown()
                    thread.join()
                require(not server.invalid and server.calls == EXPECTED)
            print(f"PASS Java vectors={len(rows)} loopback GET=4 POST=2 events-off redirect HTTP-error size-limit")
            if args.android_jar:
                stage = "Android platform compile"
                require(args.android_jar.is_file())
                subprocess.run(compile_java + ["-classpath", str(args.android_jar.resolve()),
                               str(SRC / "HallClient.java"), str(SRC / "HallButton.java")],
                               check=True, timeout=60, capture_output=True)
                print("PASS Android source compile only")
            else:
                print("SKIP Android source compile (supply --android-jar)")
        except (OSError, ValueError, KeyError, subprocess.SubprocessError):
            raise SystemExit(f"FAIL {stage} (check JDK, local fixtures and platform path)") from None


if __name__ == "__main__":
    main()
