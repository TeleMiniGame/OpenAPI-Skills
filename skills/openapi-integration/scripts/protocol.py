"""Offline MiniGame V4 signing and wire-format checks. Python 3.10+."""
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote, urlencode

FIXTURES = Path(__file__).resolve().parents[1] / "assets" / "fixtures"
SHARED = {"slot_id", "user_id", "device_id", "device_brand", "device_model",
          "language", "country", "orientation"}
FIELDS = {
    "slot": SHARED | {"categories", "app_ids", "page", "page_size", "request_id"},
    "event": SHARED | {"content_ids", "position", "app_id", "session_id", "device_type",
                       "viewport", "app_version", "display_duration", "play_start_ts",
                       "play_stop_ts", "play_duration"},
}
HEADERS = {"sign", "x-md-global-cid", "x-user-ip"}
EVENTS = {"show", "click", "vplay"}


class CheckError(ValueError):
    """Use fixed diagnostic labels only. Never include arguments, payloads or URLs."""


class SessionExpired(CheckError):
    pass


def require(condition, reason):
    if not condition:
        raise CheckError(reason)


def present(value):
    return isinstance(value, str) and value != "" and value == value.strip()


def integer(value, low=0, high=2**63 - 1):
    return type(value) is int and low <= value <= high


def _unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def _invalid_constant(_):
    raise CheckError("invalid JSON number")


def read_json(path):
    with Path(path).open("rb") as source:
        data = source.read(4_194_305)
    require(len(data) <= 4_194_304, "file exceeds offline limit")
    return json.loads(data.decode("utf-8-sig"), object_pairs_hook=_unique,
                      parse_constant=_invalid_constant)


def _params(kind, params):
    require(kind in FIELDS and isinstance(params, dict), "expected slot or event fields")
    allowed = FIELDS[kind] | HEADERS
    if kind == "event":
        allowed.add("event_id")  # Path metadata in a test vector only.
    require(params.keys() <= allowed, "unexpected parameter")
    result = {}
    for name, value in params.items():
        if name not in FIELDS[kind] or value is None or value == "":
            continue
        require(type(value) in (int, str), "expected text or integer")
        result[name] = value
    return result


def signature(kind, params, api_key, ts):
    """Hash the decoded values. The caller supplies one header timestamp."""
    require(present(api_key) and integer(ts, 1_000_000_000, 9_999_999_999),
            "check signing input and timestamp in seconds")
    values = _params(kind, params)
    if kind == "slot":
        values.pop("request_id", None)
    values["ts"] = ts
    canonical = "&".join(f"{k}={values[k]}" for k in sorted(values))
    return hashlib.sha256((api_key + canonical).encode("utf-8")).hexdigest()


def prepare(kind, params, api_key, ts, client_id):
    """Return an in-memory wire example. Never log the returned headers or payload."""
    require(isinstance(client_id, str) and re.fullmatch(r"[0-9]+", client_id),
            "merchant must be decimal text")
    values = _params(kind, params)
    require(present(values.get("slot_id")), "missing slot_id")
    headers = {"x-md-global-cid": client_id, "ts": str(ts),
               "sign": signature(kind, values, api_key, ts)}
    if kind == "slot":
        return {"method": "GET", "path": "/openapi/v4/game/slot", "headers": headers,
                "query": urlencode(values, quote_via=quote)}
    event = params.get("event_id")
    require(event in EVENTS and present(values.get("content_ids")), "missing event or content")
    headers["Content-Type"] = "application/json"
    return {"method": "POST", "path": f"/api/wy/report/{event}", "headers": headers,
            "body": json.dumps(values, ensure_ascii=False, separators=(",", ":")).encode("utf-8")}


def envelope(status, body, *, flow=False):
    require(integer(status, 100, 599), "invalid HTTP status")
    if flow and status in (200, 500) and isinstance(body, dict) and body.get("code") == 500:
        if body.get("message") in ("paging session expired, please request from page 1",
                                   "paging session invalid, please request from page 1"):
            raise SessionExpired("paging session expired or invalid")
    require(200 <= status < 300, "HTTP error")
    require(isinstance(body, dict) and integer(body.get("code")), "invalid response code")
    if body["code"] != 200:
        labels = {400: "business 400", 401: "business 401", 403: "business 403",
                  404: "business 404", 500: "business 500", 503: "business 503"}
        raise CheckError(labels.get(body["code"], "business error"))
    require(isinstance(body.get("data"), dict), "missing response data")
    return body["data"]


def check_vectors(cases):
    cases = cases if isinstance(cases, list) else [cases]
    require(cases, "missing signature vectors")
    for index, case in enumerate(cases, 1):
        require(isinstance(case, dict), "invalid vector")
        actual = signature(case["kind"], case["params"], case["api_key"], case["ts"])
        require(actual == case["expected"], f"signature mismatch at case {index}")
    return len(cases)


def cli(command, usage):
    args = sys.argv[1:]
    if args in (["-h"], ["--help"]):
        print(usage)
        return 0
    try:
        print(command(args))
        return 0
    except CheckError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    except (OSError, KeyError, TypeError, ValueError, RecursionError, OverflowError):
        print("Invalid arguments, unreadable file or malformed input.", file=sys.stderr)
        print(usage, file=sys.stderr)
        return 2


def main(args):
    if args == ["vectors"]:
        source = FIXTURES / "signatures.json"
    elif len(args) == 2 and args[0] == "check":
        source = args[1]
    else:
        raise ValueError
    count = check_vectors(read_json(source))
    return f"PASS: {count} signature cases"


if __name__ == "__main__":
    sys.exit(cli(main, "protocol.py vectors | check FILE.json"))
