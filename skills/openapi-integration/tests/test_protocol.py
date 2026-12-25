"""Conformance tests against frozen synthetic digests shared by all examples."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import parse_qsl, quote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import protocol as p


class SigningTests(unittest.TestCase):
    def setUp(self):
        self.vectors = p.read_json(p.FIXTURES / "signatures.json")
        self.cases = {v["name"]: v for v in self.vectors}

    def test_golden_and_negative_controls(self):
        self.assertEqual(p.check_vectors(self.vectors), 9)
        for case in self.vectors:
            with self.assertRaises(p.CheckError):
                p.check_vectors(dict(case, ts=case["ts"] + 1))
            with self.assertRaises(p.CheckError):
                p.check_vectors(dict(case, params=dict(case["params"], slot_id="other")))
            with self.assertRaises(p.CheckError):
                p.check_vectors(dict(case, api_key="another-fixture"))

    def test_signature_sensitive_fields(self):
        for name, key in (("history-raw", "app_ids"), ("flow-first", "page_size"),
                          ("show-batch", "position"), ("vplay-ms", "play_duration"),
                          ("slot-utf8", "user_id"), ("zero-signing-only", "display_duration")):
            case = self.cases[name]
            params = case["params"].copy()
            del params[key]
            with self.assertRaises(p.CheckError):
                p.check_vectors(dict(case, params=params))
        case = self.cases["history-raw"]
        raw = case["params"]["app_ids"]
        for altered in (quote(raw), raw.strip(), raw.replace(" ", ""), "game-a,game-b"):
            with self.assertRaises(p.CheckError):
                p.check_vectors(dict(case, params=dict(case["params"], app_ids=altered)))

    def test_wire_round_trip_and_non_transmission(self):
        cid = "9007199254740993123"
        for v in self.vectors:
            params = v["params"]
            req = p.prepare(v["kind"], params, v["api_key"], v["ts"], cid)
            self.assertTrue(req["headers"]["sign"] == v["expected"])
            self.assertTrue(req["headers"]["x-md-global-cid"] == cid)
            self.assertTrue(req["headers"]["ts"] == str(v["ts"]))
            self.assertFalse(v["api_key"] in repr(req))
            if v["kind"] == "slot":
                self.assertEqual(req["method"], "GET")
                self.assertEqual(req["path"], "/openapi/v4/game/slot")
                wire = dict(parse_qsl(req["query"], keep_blank_values=True))
                self.assertNotIn("body", req)
                if v["name"] == "history-raw":
                    self.assertTrue("%2C%20" in req["query"])
            else:
                self.assertEqual(req["method"], "POST")
                self.assertEqual(req["path"], "/api/wy/report/" + params["event_id"])
                self.assertEqual(req["headers"]["Content-Type"], "application/json")
                wire = json.loads(req["body"])
                self.assertNotIn("query", req)
            for name, value in params.items():
                if name in {"x-user-ip", "x-md-global-cid", "event_id", "sign"} or value in ("", None):
                    self.assertNotIn(name, wire)
                else:
                    self.assertTrue(wire[name] == (str(value) if v["kind"] == "slot" else value))
            self.assertTrue(p.signature(v["kind"], wire, v["api_key"], v["ts"]) == v["expected"])

    def test_ambiguous_or_unsafe_input(self):
        case = self.vectors[0]
        for fields in ({"ts": 1700000000000}, {"params": {"page": True}},
                       {"params": {"api_key": "do-not-echo"}}, {"params": {"language": ["en"]}},
                       {"params": {"ts": 1700000000}}, {"params": {"page_size": 3.0}}):
            with self.assertRaises(p.CheckError):
                p.check_vectors(dict(case, **fields))
        with self.assertRaises(p.CheckError):
            p.prepare("slot", case["params"], case["api_key"], case["ts"], 9007199254740993)

    def test_cli_redacts_invalid_json_fields_paths_and_signatures(self):
        with tempfile.TemporaryDirectory(prefix="space in path ") as tmp:
            path = Path(tmp) / "do-not-echo.json"

            def run(script, *args):
                cmd = [sys.executable, "-B", str(ROOT / "scripts" / script), *args]
                result = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True, timeout=10)
                self.assertFalse(any(value in result.stdout + result.stderr for value in
                                     ("do-not-echo", self.vectors[0]["expected"], "Traceback")))
                return result.returncode

            self.assertEqual(run("protocol.py", "vectors"), 0)
            path.write_text(json.dumps(dict(self.vectors[0], api_key="do-not-echo")), encoding="utf-8")
            self.assertEqual(run("protocol.py", "check", path), 1)
            for error in ('{"key":"do-not-echo"', '{"key":"do-not-echo","key":2}', '[NaN]'):
                path.write_text(error, encoding="utf-8")
                for script, args in (("protocol.py", ["check"]), ("components.py", ["gameFlow"]),
                                     ("events.py", [])):
                    self.assertNotEqual(run(script, *args, path), 0)
            self.assertEqual(run("protocol.py", "--do-not-echo"), 2)


if __name__ == "__main__":
    unittest.main()
