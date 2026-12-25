"""Correlate synthetic UI signals, dispatched payloads and mock receipt counts."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.components import SIZES, check_response, display
from scripts.events import Interaction, check_event, check_trace, receipt
from scripts.protocol import CheckError, FIXTURES, read_json


def accepted(count):
    return {"code": 200, "data": {"received": count}}


class EventTests(unittest.TestCase):
    def setUp(self):
        self.trace = read_json(FIXTURES / "events.json")
        self.cases = read_json(FIXTURES / "components.json")
        self.sent = []

    def receiver(self, event, body):
        self.sent.append((event, body))
        return accepted(len(body["content_ids"].split(",")))

    def mount(self, component, *, report=None, auto=False, **options):
        data = check_response(component, self.cases[component])
        entries = display(component, data, **options)
        return Interaction(component, "demo-" + component, data["request_id"], entries,
                           report or self.receiver, sdk_auto=auto)

    def test_all_components_and_attribution_scope(self):
        self.assertEqual({record["component"] for record in self.trace}, set(self.cases))
        self.assertEqual(check_trace(self.trace), 14)
        for record in self.trace:
            with self.assertRaises(CheckError):
                check_trace([record, record])
            with self.assertRaises(CheckError):
                check_trace([record, dict(record, request_id="rebound")])
            other = deepcopy(record)
            other["slot_id"] = other["body"]["slot_id"] = "another-slot"
            self.assertEqual(check_trace([record, other]), 2 * len(check_event(record)))
        record = self.trace[0]
        del record["expected_session_id"]
        del record["body"]["session_id"]
        self.assertEqual(check_trace([record]), 1)

    def test_reject_misattribution_and_incorrect_receipts(self):
        show = next(r for r in self.trace if r["component"] == "threeCards")
        for invalid in ({"content_ids": "demo-a,demo-b,demo-c"}, {"position": "1,3,2"},
                        {"position": "0,1,2"}, {"position": 1}, {"position": "1"},
                        {"content_ids": "demo-d,demo-d,demo-c"}, {"app_ids": "demo-d"},
                        {"slot_id": "other"}, {"session_id": "other"}, {"event_id": "click"},
                        {"request_id": "not-a-body-field"}, {"display_duration": -1}):
            with self.assertRaises(CheckError):
                check_event(dict(show, body=dict(show["body"], **invalid)))
        for body in (accepted(1), accepted(0), accepted(4), accepted("3"), {"code": 500},
                     {"code": 200}, {"code": 200, "data": {}}, None):
            with self.assertRaises(CheckError):
                check_trace([dict(show, response=body)])
        with self.assertRaises(CheckError):
            receipt(1, accepted(1), status=503)
        with self.assertRaises(CheckError):
            receipt(1, accepted(True))
        with self.assertRaises(CheckError):
            check_event(dict(show, sdk_auto=True))
        with self.assertRaises(CheckError):
            check_event(dict(show, sender="sdk"))

    def test_only_two_visible_of_100_and_no_hidden_or_repeated_shows(self):
        data = self.cases["newGames"]["data"]
        data["items"] = [dict(data["items"][0], id=f"g-{i}") for i in range(100)]
        data["total"] = 100
        ui = self.mount("newGames")
        self.assertEqual(len(ui.entries), 100)
        ui.visible(ui.entries, active=False)
        self.assertEqual(self.sent, [])
        ui.visible(["g-1", "g-98", "g-1"])
        ui.visible(["g-98", "g-1"])
        self.assertEqual(len(self.sent), 1)
        self.assertEqual(self.sent[0][1]["content_ids"], "g-1,g-98")
        self.assertEqual(ui.errors, 0)

    def test_two_games_three_sizes_one_show_and_actual_click(self):
        data = self.cases["longBanner"]["data"]
        failed = {v["url"] for v in data["items"][0]["detail"]["banner_variants"]}
        ui = self.mount("longBanner", failed=failed)
        for size in SIZES:
            mounted = display("longBanner", data, size=size, failed=failed)
            ui.visible([entry.content for entry in mounted])
        opened = []
        self.assertFalse(ui.click("demo-a", "tap", opened.append))
        self.assertTrue(ui.click("demo-b", "tap", lambda url: opened.append(url) or True))
        self.assertEqual(opened, [data["items"][1]["link"]])
        self.assertEqual([(name, body["content_ids"]) for name, body in self.sent],
                         [("show", "demo-b"), ("click", "demo-b")])

    def test_three_cards_fallback_inherits_position(self):
        first = self.cases["threeCards"]["data"]["items"][0]["detail"]
        ui = self.mount("threeCards", failed={first["flash"], first["banner"]})
        ui.visible(ui.entries)
        ui.click("demo-d", "tap", lambda url: True)
        self.assertEqual([(e, b["position"], b["content_ids"]) for e, b in self.sent],
                         [("show", "1,2,3", "demo-d,demo-b,demo-c"), ("click", "1", "demo-d")])

    def test_game_center_and_distinct_sender(self):
        ui = self.mount("gameCenter")
        ui.visible(ui.entries)
        ui.click("game_center", "tap", lambda url: True)
        self.assertEqual([body["content_ids"] for _, body in self.sent], ["game_center"] * 2)
        ui = self.mount("gameCenter", auto=True)
        ui.visible(ui.entries)
        ui.click("game_center", "tap", lambda url: True)
        self.assertEqual(len(self.sent), 2)

    def test_video_started_pause_once_and_playback_failures(self):
        ui = self.mount("bigVideo", auto=True)
        ui.visible(ui.entries)
        ui.paused("demo-a", 1700000000000)
        self.assertFalse(self.sent)
        ui.started("demo-a", 1700000000000)
        ui.started("demo-a", 1700000001000)
        ui.paused("demo-a", 1700000001500)
        ui.paused("demo-a", 1700000001700)
        self.assertEqual(len(self.sent), 1)
        event, body = self.sent[0]
        self.assertEqual((event, body["play_duration"]), ("vplay", 1500))
        record = next(r for r in self.trace if r["event_id"] == "vplay")
        self.assertEqual(check_event(dict(record, sdk_auto=True, body=body)), ["demo-a"])
        for invalid in ({"play_duration": 0}, {"play_start_ts": 1700000000},
                        {"play_stop_ts": 1700000000000}, {"play_start_ts": None}):
            with self.assertRaises(CheckError):
                check_event(dict(record, body=dict(body, **invalid)))
        with self.assertRaises(CheckError):
            check_event(dict(record, played=False))
        broken = self.mount("bigVideo", failed={ui.entries["demo-a"].video})
        broken.started("demo-a", 1700000000000)
        broken.paused("demo-a", 1700000001000)
        self.assertEqual(len(self.sent), 1)

    def test_report_failures_do_not_block_navigation_or_resend_click(self):
        for error in (TimeoutError(), ValueError(), RuntimeError(), {"code": 503}, accepted(0)):
            sends, opens = [], []

            def report(event, body):
                sends.append(event)
                if isinstance(error, Exception):
                    raise error
                return error

            def navigate(url):
                opens.append(url)
                if len(opens) == 1:
                    raise OSError()
                return True

            ui = self.mount("bigCard", report=report)
            self.assertFalse(ui.click("demo-a", "first", navigate))
            self.assertFalse(ui.click("demo-a", "first", navigate))
            self.assertTrue(ui.click("demo-a", "second", navigate))
            self.assertEqual((len(opens), len(sends), ui.errors), (2, 2, 2))


if __name__ == "__main__":
    unittest.main()
