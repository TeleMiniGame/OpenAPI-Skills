"""Synthetic response, fallback, local history and cursor behavior."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts import components as c
from scripts.protocol import CheckError, FIXTURES, SessionExpired, read_json


def game(key, request="flow"):
    return {"id": key, "link": f"https://games.example/{key}?a=x%2By#request_id={request}",
            "detail": {"icon": f"https://images.example/{key}.png"}}


class ComponentTests(unittest.TestCase):
    def setUp(self):
        self.cases = read_json(FIXTURES / "components.json")

    def test_every_component_and_empty_response(self):
        self.assertEqual(len(self.cases), 9)
        for name, response in self.cases.items():
            data = c.check_response(name, response)
            entries = c.display(name, data)
            self.assertEqual(len(entries), c.PRIMARY.get(name, len(data["items"]) or 1))
            data.update(total=0, items=[], m_icon_mode="")
            empty = c.display(name, c.check_response(name, response))
            if name == "gameCenter":
                self.assertEqual((empty[0].content, empty[0].link), ("game_center", data["hall_url"]))
            else:
                self.assertEqual(empty, [])

    def test_business_errors_http_failures_invalid_shape(self):
        for code in (400, 401, 403, 404, 500, 503, "200", True, 200.0):
            with self.assertRaises(CheckError):
                c.check_response("bigCard", dict(self.cases["bigCard"], code=code))
        with self.assertRaises(CheckError):
            c.check_response("bigCard", self.cases["bigCard"], 503)
        for bad in ({"items": None}, {"total": False}, {"total": 3}, {"request_id": ""},
                    {"m_icon_mode": "unknown"}):
            with self.assertRaises(CheckError):
                c.check_response("bigCard", {"code": 200, "data": dict(self.cases["bigCard"]["data"], **bad)})
        for url in ("http://example.invalid/", "javascript:alert(1)", "https://user@example.invalid",
                    "https://example.invalid\n", "https://a.example\\@b.example", "https://invalid:99999/"):
            self.assertFalse(c.secure(url))

    def test_no_fake_backups_and_bad_asset_replacement(self):
        for name in c.PRIMARY:
            data = self.cases[name]["data"]
            original = c.display(name, data)
            failed = set()
            for index in range(c.PRIMARY[name]):
                failed.add(original[index].image)
            # Let the primary try all of its media before consuming a spare.
            for _ in range(4):
                resolved = c.display(name, data, failed=failed)
                for entry in resolved:
                    if entry.content in {item.content for item in original}:
                        failed.update((entry.image, entry.video))
            self.assertEqual([e.content for e in resolved], [i["id"] for i in data["items"][len(original):]])
            self.assertEqual([e.position for e in resolved], [e.position for e in original])
            self.assertEqual([e.link for e in resolved], [i["link"] for i in data["items"][len(original):]])
            data["items"] = data["items"][:len(original)]
            self.assertEqual(c.display(name, data, failed=failed), [])

    def test_long_banner_dimensions_and_badges(self):
        response = self.cases["longBanner"]
        data = c.check_response("longBanner", response)
        for i, size in enumerate(c.SIZES):
            entry, = c.display("longBanner", data, size=size)
            self.assertEqual(entry.image, data["items"][0]["detail"]["banner_variants"][i]["url"])
            self.assertIsNone(entry.image_badge)
        data["m_icon_mode"] = "overlay"
        self.assertTrue(c.display("longBanner", data)[0].image_badge)
        data["items"][0]["detail"]["banner_variants"][1]["url"] = ""
        self.assertEqual(c.display("longBanner", data)[0].content, "demo-b")
        data["items"][1]["detail"]["banner_variants"].pop()
        with self.assertRaises(CheckError):
            c.check_response("longBanner", response)
        video, = c.display("bigVideo", self.cases["bigVideo"]["data"])
        self.assertTrue(video.video_badge)
        self.assertIsNone(video.image_badge)

    def test_fixed_caps_no_extra_pages_and_new_game_order(self):
        for name, cap in (("randomGames", 20), ("historyGames", 20), ("newGames", 100)):
            response = self.cases[name]
            data = response["data"]
            data.update(items=[game(f"g-{cap - i}") for i in range(cap)], total=cap)
            if name == "newGames":
                for i, item in enumerate(data["items"]):
                    item["detail"]["new_game_published_at"] = 1700000000 if i < cap - 1 else None
            entries = c.display(name, c.check_response(name, response))
            self.assertEqual([e.content for e in entries], [item["id"] for item in data["items"]])
            data["items"].append(game("excess"))
            data["total"] += 1
            with self.assertRaises(CheckError):
                c.check_response(name, response)
            for extra in ({"page": 0}, {"page": -1}, {"page": 2}, {"page_size": 1},
                          {"request_id": "old"}):
                with self.assertRaises(CheckError):
                    c.check_query(name, dict(extra, slot_id="demo"))
        for stamp in ("1700000000", 1700000000000, False):
            response = self.cases["newGames"]
            data = response["data"]
            data.update(items=data["items"][:1], total=1)
            data["items"][0]["detail"]["new_game_published_at"] = stamp
            with self.assertRaises(CheckError):
                c.check_response("newGames", response)

    def test_history_validation_including_utf8_limit_and_duplicates(self):
        self.assertEqual(c.history_ids("   "), [])
        self.assertEqual(c.history_ids(" b, a,b,A.1-c_X "), ["b", "a", "A.1-c_X"])
        self.assertEqual(len(c.history_ids("x" * 4096)[0]), 4096)
        many = ",".join(map(str, range(20)))
        self.assertEqual(len(c.history_ids(many + ",0,1,2")), 20)
        for value in (many + ",20", "x" * 4094 + "\u3000", "a,,c", ",x", "x,", "a,   ,b",
                      ".", "..", "a/b", "a\\b", "a%2Fb", "a+b", "游戏", "a b", ["a", "b"]):
            with self.assertRaises(CheckError):
                c.history_ids(value)
        with self.assertRaises(CheckError):
            c.check_query("randomGames", {"slot_id": "demo", "app_ids": "a"})

    def test_prune_only_complete_successful_unfiltered_refresh(self):
        old = [game(key) for key in ("demo-b", "removed", "demo-a")]
        response = self.cases["historyGames"]
        query = {"slot_id": "demo", "app_ids": "demo-b,removed, demo-a,demo-b"}
        updated = c.refresh_history(old, query, response, complete=True)
        self.assertEqual(updated, response["data"]["items"])
        for q, flags in ((query, {}), (query, {"filtered": True, "complete": True}),
                         (dict(query, orientation="horizontal"), {"complete": True}),
                         (dict(query, app_ids="demo-b,demo-a"), {"complete": True})):
            self.assertEqual(len(c.refresh_history(old, q, response, **flags)), 3)
        for bad in ({"code": 503}, {"code": 200, "data": dict(response["data"], total=3)}):
            with self.assertRaises(CheckError):
                c.refresh_history(old, query, bad, complete=True)
        self.assertEqual(len(old), 3)
        response["data"].update(total=0, items=[])
        self.assertEqual(c.refresh_history(old, query, response, complete=True), [])
        self.assertTrue(response["data"]["hall_url"] and response["data"]["history_url"])


class Catalog:
    """Independent in-memory counterpart. Freeze first-page size, scope and order."""
    def __init__(self, count=135):
        self.ids = [f"g-{count - i}" for i in range(count)]
        self.serial = 0

    def serve(self, query, merchant="demo"):
        page = query["page"]
        scope = merchant, {k: v for k, v in query.items() if k not in ("page", "page_size", "request_id")}
        if page == 1:
            if "request_id" in query:
                raise AssertionError("old session on first page")
            self.size = query.get("page_size", 10)
            self.scope = scope
            self.serial += 1
            self.id = f"flow-{self.serial}"
        elif query.get("request_id") != self.id or self.scope != scope:
            return {"code": 500, "message": "paging session invalid, please request from page 1"}
        elif query.get("page_size", self.size) != self.size:
            return {"code": 400}
        batch = self.ids[(page - 1) * self.size:page * self.size]
        return {"code": 200, "data": {"items": [game(key, self.id) for key in batch],
                "total": len(self.ids) if batch else 0, "request_id": self.id, "m_icon_mode": "overlay"}}


class PaginationTests(unittest.TestCase):
    def test_135_ordered_no_truncation_or_duplicates(self):
        flow, source = c.Flow("demo", 50, language="en"), Catalog()
        for count in (50, 100, 135):
            ticket, query = flow.begin()
            if count > 50:
                self.assertNotIn("page_size", query)
                self.assertEqual(query["request_id"], source.id)
            flow.finish(ticket, source.serve(query))
            self.assertEqual(len(flow.items), count)
        self.assertFalse(flow.more)
        self.assertEqual([e.content for e in flow.items], source.ids)
        self.assertEqual([e.position for e in flow.items], list(range(1, 136)))

    def test_20_inheritance_conflict_and_scope(self):
        source, flow = Catalog(), c.Flow("demo", 20, country="SG")
        ticket, query = flow.begin()
        flow.finish(ticket, source.serve(query))
        ticket, altered = flow.begin(continuation_size=10)
        self.assertEqual(flow.finish(ticket, source.serve(altered)), "conflict")
        self.assertEqual(flow.page, 2)
        ticket, query = flow.begin()
        self.assertNotIn("page_size", query)
        self.assertEqual(query["request_id"], altered["request_id"])
        for key in ("slot_id", "language", "orientation", "country"):
            self.assertEqual(source.serve(dict(query, **{key: "other"}))["code"], 500)
        self.assertEqual(source.serve(query, merchant="other")["code"], 500)
        self.assertEqual(source.serve(dict(query, page_size=20)), source.serve(query))
        flow.finish(ticket, source.serve(query))
        self.assertEqual(len(flow.items), 40)

    def test_default_size_empty_shrink_and_short_page(self):
        for size in (0, 51, 1.2, False):
            with self.assertRaises(CheckError):
                c.Flow("demo", size).begin()
        source, flow = Catalog(14), c.Flow("demo")
        ticket, query = flow.begin()
        self.assertNotIn("page_size", query)
        flow.finish(ticket, source.serve(query))
        source.ids = source.ids[:12]
        ticket, query = flow.begin()
        self.assertEqual(flow.finish(ticket, source.serve(query)), "done")
        self.assertEqual(len(flow.items), 12)
        flow.refresh()
        source.ids.clear()
        ticket, query = flow.begin()
        self.assertEqual(flow.finish(ticket, source.serve(query)), "done")
        self.assertFalse(flow.items)

    def test_empty_page_stops_despite_stale_total(self):
        source, flow = Catalog(55), c.Flow("demo", 10)
        ticket, query = flow.begin()
        flow.finish(ticket, source.serve(query))
        ticket, query = flow.begin()
        body = source.serve(query)
        body["data"]["items"] = []
        self.assertEqual(flow.finish(ticket, body), "done")
        self.assertEqual(len(flow.items), 10)

    def test_expiry_restart_once_and_no_retry_of_generic_error(self):
        source, flow = Catalog(), c.Flow("demo", 1)
        expired = {"code": 500, "message": "paging session expired, please request from page 1"}
        for i in range(2):
            ticket, query = flow.begin()
            self.assertNotIn("request_id", query)
            flow.finish(ticket, source.serve(query))
            ticket, query = flow.begin()
            if i == 0:
                self.assertEqual(flow.finish(ticket, expired), "restart")
                self.assertEqual(flow.items, [])
            else:
                with self.assertRaises(SessionExpired):
                    flow.finish(ticket, expired, status=500)
                self.assertFalse(flow.more)
        flow.refresh()
        with self.assertRaises(CheckError):
            flow.finish(flow.begin()[0], {"code": 500, "message": "slot unavailable"})
        self.assertFalse(flow.more)

    def test_stale_response_parallel_retry_and_cancel(self):
        flow, source = c.Flow("demo", 20), Catalog()
        old, query = flow.begin()
        late = source.serve(query)
        with self.assertRaises(CheckError):
            flow.begin()
        flow.refresh()
        active, query = flow.begin()
        self.assertEqual(flow.finish(old, late), "stale")
        self.assertEqual(flow.finish(active, failure="timeout"), "retry")
        retry, again = flow.begin()
        self.assertEqual(query, again)
        flow.finish(retry, source.serve(again))
        self.assertEqual(flow.finish(active, late), "stale")
        self.assertEqual(len(flow.items), 20)
        self.assertEqual(flow.finish(flow.begin()[0], failure="network"), "retry")
        with self.assertRaises(CheckError):
            flow.finish(flow.begin()[0], failure="network")
        flow.refresh()
        with self.assertRaises(CheckError):
            flow.finish(flow.begin()[0], failure="cancelled")
        self.assertFalse(flow.more)

    def test_dedup_keep_positions_and_stop_stalled_or_mismatched_session(self):
        source, flow = Catalog(), c.Flow("demo", 2)
        for index in range(5):
            ticket, query = flow.begin()
            body = source.serve(query)
            if index == 1:
                body["data"]["items"][0] = game(source.ids[1])
            if index > 1:
                body["data"]["items"] = [game(source.ids[0]), game(source.ids[1])]
            flow.finish(ticket, body)
        self.assertEqual([e.position for e in flow.items], [1, 2, 4])
        self.assertFalse(flow.more)
        flow.refresh()
        ticket, query = flow.begin()
        flow.finish(ticket, source.serve(query))
        ticket, query = flow.begin()
        body = source.serve(query)
        body["data"]["request_id"] = "different"
        with self.assertRaises(CheckError):
            flow.finish(ticket, body)
        self.assertEqual(len(flow.items), 2)


if __name__ == "__main__":
    unittest.main()
