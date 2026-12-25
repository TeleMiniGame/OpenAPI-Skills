"""Check synthetic interaction traces against a known visible set and receipt."""
import sys

if __package__:
    from .components import LIMITS, PRIMARY
    from .protocol import (EVENTS, FIELDS, FIXTURES, cli, envelope, integer,
                           present, read_json, require)
else:
    from components import LIMITS, PRIMARY
    from protocol import (EVENTS, FIELDS, FIXTURES, cli, envelope, integer,
                          present, read_json, require)


def receipt(expected, response, status=200):
    accepted = envelope(status, response).get("received")
    require(integer(expected, 1) and integer(accepted, 1) and expected == accepted,
            "receipt count mismatch")


def check_event(record):
    """The record has separate evidence (visible IDs, owner, action) and POST body."""
    require(isinstance(record, dict), "invalid event record")
    component, event, body = record["component"], record["event_id"], record["body"]
    require(event in EVENTS and component in LIMITS, "invalid component or event")
    require(isinstance(body, dict) and body.keys() <= FIELDS["event"], "invalid event fields")
    require(present(record["slot_id"]) and "," not in record["slot_id"]
            and record["slot_id"] == body.get("slot_id"), "check event slot")
    require(present(record["request_id"]), "missing source request")
    if "expected_session_id" in record:
        require(present(record["expected_session_id"])
                and record["expected_session_id"] == body.get("session_id"), "session mismatch")
    automatic = record.get("sdk_auto", False)
    require(type(automatic) is bool, "invalid reporting mode")
    owner = "sdk" if automatic and event in ("show", "click") else "host"
    require(record.get("sender", "host") == owner, "wrong reporting owner")

    visible = record["visible"]
    require(isinstance(visible, dict) and present(body.get("content_ids")), "missing visibility or IDs")
    require(all(present(key) and integer(index, 1) for key, index in visible.items())
            and len(set(visible.values())) == len(visible), "invalid or duplicate visible positions")
    require(present(record.get("instance", record["slot_id"])), "invalid placement instance")
    ids = body["content_ids"].split(",")
    require(len(ids) <= 500 and len(set(ids)) == len(ids), "duplicate or oversized batch")
    require(event == "show" or (len(ids) == 1 and present(record.get("action"))),
            "expected one interaction")
    require(all(present(key) and key in visible and integer(visible[key], 1) for key in ids),
            "content missing from visible positions")
    if component == "gameCenter":
        require(ids == ["game_center"], "invalid gameCenter content")
    if component in PRIMARY:
        require(all(visible[key] <= PRIMARY[component] for key in ids), "backup position")
    if "position" in body or component == "threeCards":
        require(body.get("position") == ",".join(str(visible[key]) for key in ids),
                "positions must match visible entries in order")

    playback = {"play_start_ts", "play_stop_ts", "play_duration"}
    if event == "vplay":
        require(component == "bigVideo" and record.get("played") is True,
                "no confirmed video playback")
        start, stop, duration = (body.get(field) for field in
                                 ("play_start_ts", "play_stop_ts", "play_duration"))
        require(integer(start, 10**12, 10**13 - 1) and integer(stop, start + 1, 10**13 - 1)
                and integer(duration, 1, stop - start), "invalid playback milliseconds")
    else:
        require(not playback.intersection(body), "unexpected playback fields")
    if "display_duration" in body:
        require(integer(body["display_duration"]), "invalid display seconds")
    if "device_type" in body:
        require(body["device_type"] in ("desktop", "mobile", "tablet", "other"), "invalid device_type")
    if "orientation" in body:
        require(body["orientation"] in ("horizontal", "vertical"), "invalid orientation")
    for field in body.keys() - playback - {"display_duration"}:
        require(present(body[field]), "invalid event text field")
    return ids


def check_trace(records):
    require(isinstance(records, list) and records, "missing event records")
    seen = set()
    for record in records:
        ids = check_event(record)
        event = record["event_id"]
        for key in ids:
            # An action identifies a gesture or a playback interval, never an HTTP attempt.
            scope = (record.get("instance", record["slot_id"]), record["slot_id"],
                     key, event, None if event == "show" else record["action"])
            require(scope not in seen, "duplicate event")
            seen.add(scope)
        receipt(len(ids), record["response"], record.get("status", 200))
    return len(seen)


class Interaction:
    """One mounted component response. Uses injected offline callbacks, never a network."""
    def __init__(self, component, slot, request_id, entries, report, *, sdk_auto=False):
        self.component, self.slot, self.request_id = component, slot, request_id
        self.entries = {entry.content: entry for entry in entries}
        self.report, self.sdk_auto = report, sdk_auto
        self.shown, self.gestures = set(), set()
        self.playing = {}
        self.errors = 0

    def emit(self, event, ids, **fields):
        if self.sdk_auto and event in ("show", "click"):
            return
        body = {"slot_id": self.slot, "content_ids": ",".join(ids),
                "session_id": self.request_id, **fields}
        if self.component == "threeCards":
            body["position"] = ",".join(str(self.entries[key].position) for key in ids)
        try:
            receipt(len(ids), self.report(event, body))
        except Exception:  # An injected reporter must never take down navigation.
            self.errors += 1

    def visible(self, ids, *, active=True):
        fresh = [key for key in dict.fromkeys(ids) if key in self.entries and key not in self.shown]
        if active and fresh:
            self.shown.update(fresh)
            self.emit("show", fresh)

    def click(self, key, gesture, navigate):
        if key not in self.entries or gesture in self.gestures:
            return False
        self.gestures.add(gesture)
        self.emit("click", [key])
        try:
            return bool(navigate(self.entries[key].link))
        except Exception:
            return False

    def started(self, key, start_ms):
        if self.component == "bigVideo" and key in self.entries and self.entries[key].video:
            self.playing.setdefault(key, start_ms)

    def paused(self, key, stop_ms):
        start = self.playing.pop(key, None)
        if start is not None and stop_ms > start:
            self.emit("vplay", [key], play_start_ts=start, play_stop_ts=stop_ms,
                      play_duration=stop_ms - start)


def main(args):
    if len(args) > 1:
        raise ValueError
    records = read_json(args[0] if args else FIXTURES / "events.json")
    count = check_trace(records)
    return f"PASS: {len(records)} offline reports, {count} matched content records"


if __name__ == "__main__":
    sys.exit(cli(main, "events.py [TRACE.json]"))
