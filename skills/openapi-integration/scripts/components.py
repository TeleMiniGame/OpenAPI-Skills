"""Validate offline V4 responses and simulate display, history and GameFlow."""
import re
import sys
from dataclasses import dataclass
from urllib.parse import urlsplit

if __package__:
    from .protocol import (FIXTURES, CheckError, SessionExpired, cli, envelope, integer,
                           present, read_json, require)
else:
    from protocol import (FIXTURES, CheckError, SessionExpired, cli, envelope, integer,
                          present, read_json, require)

LIMITS = {"bigCard": 2, "threeCards": 6, "bigVideo": 2, "longBanner": 2, "gameCenter": 0,
          "gameFlow": 50, "newGames": 100, "randomGames": 20, "historyGames": 20}
PRIMARY = {"bigCard": 1, "bigVideo": 1, "longBanner": 1, "threeCards": 3}
SIZES = ((720, 90), (746, 90), (750, 200))


def history_ids(raw):
    """Validate a copy. Use the original string for signing and transmission."""
    require(isinstance(raw, str) and len(raw.encode("utf-8")) <= 4096, "check app_ids bytes")
    if not raw.strip():
        return []
    ids = list(dict.fromkeys(part.strip() for part in raw.split(",")))
    require(len(ids) <= 20, "too many history IDs")
    for key in ids:
        require(key not in (".", "..") and re.fullmatch(r"[A-Za-z0-9_.-]+", key),
                "invalid history ID")
    return ids


def check_query(component, query):
    require(component in LIMITS and isinstance(query, dict) and present(query.get("slot_id")),
            "check component and slot")
    page = query.get("page", 1)
    require(integer(page, 1), "invalid page")
    if component == "gameFlow":
        require(integer(query.get("page_size", 10), 1, 50), "invalid page_size")
        require(("request_id" not in query if page == 1 else present(query.get("request_id"))),
                "check paging session")
    else:
        require("page_size" not in query and page == 1 and "request_id" not in query,
                "paging is for gameFlow")
    if component == "historyGames":
        history_ids(query.get("app_ids", ""))
    else:
        require("app_ids" not in query, "app_ids is for historyGames")


def secure(url):
    if not present(url) or "\\" in url or any(ord(c) <= 32 or ord(c) == 127 for c in url):
        return False
    try:
        parts = urlsplit(url)
        return bool(parts.scheme == "https" and parts.hostname and parts.username is None
                    and parts.port != 0)
    except ValueError:
        return False


def check_response(component, response, status=200):
    """Validate the documented response shape. A successful empty list is distinct."""
    require(component in LIMITS, "unknown component")
    data = envelope(status, response, flow=component == "gameFlow")
    items, total = data.get("items"), data.get("total")
    require(isinstance(items, list) and integer(total), "invalid items or total")
    require(len(items) <= LIMITS[component] and len(items) <= total, "too many items")
    require(component == "gameFlow" or len(items) == total, "inconsistent total")
    require(present(data.get("request_id")), "missing request_id")
    if items:
        require(data.get("m_icon_mode") in ("composited", "overlay"), "invalid m_icon_mode")
    if component in ("gameCenter", "historyGames"):
        require(secure(data.get("hall_url")), "invalid hall_url")
    if component == "historyGames":
        require(secure(data.get("history_url")), "invalid history_url")
    seen = set()
    for item in items:
        require(isinstance(item, dict) and present(item.get("id")) and "," not in item["id"],
                "invalid content ID")
        require(item["id"] not in seen, "duplicate content ID")
        seen.add(item["id"])
        require(secure(item.get("link")), "invalid game link")
        detail = item.get("detail")
        require(isinstance(detail, dict), "missing detail")
        if component == "newGames":
            stamp = detail.get("new_game_published_at", False)
            require(stamp is None or integer(stamp, 1, 9_999_999_999), "invalid release seconds")
        if component == "longBanner":
            variants = detail.get("banner_variants")
            require(isinstance(detail.get("banner"), str) and isinstance(variants, list)
                    and len(variants) == 3, "check banner and three variants")
            sizes = set()
            for v in variants:
                require(isinstance(v, dict) and integer(v.get("width")) and integer(v.get("height"))
                        and isinstance(v.get("url"), str), "invalid variant")
                sizes.add((v["width"], v["height"]))
            require(sizes == set(SIZES), "incorrect variant dimensions")
    return data


def refresh_history(previous, query, response, *, complete=False, filtered=False, status=200):
    """Return a new list. No storage writes. Exclusions or partial coverage prevent deletion."""
    check_query("historyGames", query)
    data = check_response("historyGames", response, status)
    requested = history_ids(query.get("app_ids", ""))
    updates = {item["id"]: item for item in data["items"]}
    require(list(updates) == [key for key in requested if key in updates],
            "history content or order mismatch")
    prior_ids = [item["id"] for item in previous]
    prune = (complete and not filtered and not query.get("orientation")
             and not query.get("categories") and requested == prior_ids)
    return [updates.get(old["id"], old) for old in previous if not prune or old["id"] in updates]


@dataclass(frozen=True)
class Entry:
    content: str
    position: int
    link: str
    image: str | None = None
    video: str | None = None
    image_badge: str | None = None
    video_badge: str | None = None


def display(component, data, *, size=(746, 90), failed=(), offset=0):
    """Resolve assets and replacement positions. Rendering alone emits no event."""
    if component == "gameCenter":
        return [Entry("game_center", 1, data["hall_url"])]
    if component == "longBanner":
        require(size in SIZES, "unknown banner size")
    items = data["items"]
    count = PRIMARY.get(component, len(items))
    spares = iter(items[count:])
    entries = []
    for position, item in enumerate(items[:count], 1 + offset):
        while item:
            detail = item["detail"]
            icon = detail.get("icon")
            if isinstance(icon, dict):
                icon = icon.get("url")
            if component == "longBanner":
                choices = [v["url"] for v in detail["banner_variants"]
                           if (v["width"], v["height"]) == size]
            elif component == "threeCards":
                choices = [detail.get("flash"), detail.get("banner")]
            elif component in ("bigCard", "bigVideo"):
                choices = [detail.get("banner"), detail.get("big_icon")]
            else:
                choices = [detail.get("banner"), detail.get("big_icon"), icon, detail.get("small_icon")]
            image = next((url for url in choices if secure(url) and url not in failed), None)
            badge = detail.get("m_icon")
            badge = badge if secure(badge) and badge not in failed else None
            overlay = component == "longBanner" and data.get("m_icon_mode") == "overlay"
            if overlay and not badge:
                image = None
            video = detail.get("video") if component == "bigVideo" else None
            if not secure(video) or video in failed or not badge:
                video = None
            if image or video or component not in PRIMARY:
                entries.append(Entry(item["id"], position, item["link"], image, video,
                                     badge if overlay else None, badge if video else None))
                break
            item = next(spares, None)
    return entries


class Flow:
    """One instance per merchant, slot and filter set. A refresh invalidates old tickets."""

    def __init__(self, slot, size=None, **filters):
        require(not (filters.keys() & {"page", "page_size", "request_id"}), "reserved filter")
        self._base = dict(filters, slot_id=slot)
        self._size = size
        self.refresh()

    def refresh(self):
        self.page, self.more = 1, True
        self.request_id = self._pending = None
        self.items, self._seen = [], set()
        self._restarted = self._retried = False
        self._stalled = 0

    def begin(self, *, continuation_size=None):
        require(self.more and self._pending is None, "flow ended or request in progress")
        require(self.page > 1 or continuation_size is None, "set first size at construction")
        query = dict(self._base, page=self.page)
        if self.page == 1 and self._size is not None:
            query["page_size"] = self._size
        if self.page > 1:
            query["request_id"] = self.request_id
            if continuation_size is not None:
                query["page_size"] = continuation_size
        check_query("gameFlow", query)
        self._size_changed = continuation_size is not None and continuation_size != (self._size or 10)
        self._pending = object()
        return self._pending, query

    def finish(self, ticket, response=None, *, status=200, failure=None):
        if ticket is None or ticket is not self._pending:
            return "stale"
        self._pending = None
        if failure in ("timeout", "network") and not self._retried:
            self._retried = True
            return "retry"
        self.more = False  # Fail closed on cancellation, invalid data and repeated failures.
        require(failure is None, "flow request stopped")
        if (self._size_changed and status in (200, 400) and isinstance(response, dict)
                and response.get("code") == 400):
            self.more = True
            return "conflict"  # Session intact. The caller can retry with inherited size.
        require(not self._size_changed, "cannot merge a different page size")
        try:
            data = check_response("gameFlow", response, status)
        except SessionExpired:
            if self.page == 1 or self._restarted:
                raise
            self.refresh()
            self._restarted = True
            return "restart"
        width = self._size or 10
        offset = (self.page - 1) * width
        count = len(data["items"])
        require(count <= width and (not count or offset + count <= data["total"]),
                "page overruns total or page_size")
        require(self.page == 1 or self.request_id == data["request_id"], "session mismatch")
        self.request_id = data["request_id"]
        before = len(self.items)
        for entry in display("gameFlow", data, offset=offset):
            if entry.content not in self._seen:
                self._seen.add(entry.content)
                self.items.append(entry)
        self._stalled = self._stalled + 1 if before == len(self.items) else 0
        self.more = count > 0 and self._stalled < 3 and self.page * width < data["total"]
        self.page += 1
        self._retried = False
        return "next" if self.more else "done"


def main(args):
    if len(args) > 3:
        raise ValueError
    cases = read_json(FIXTURES / "components.json") if len(args) < 2 else {args[0]: read_json(args[1])}
    require(isinstance(cases, dict), "invalid fixture set")
    if not args:
        require(set(cases) == set(LIMITS), "incomplete fixture set")
    for component in args[:1] or LIMITS:
        require(component in LIMITS, "unknown component")
        data = check_response(component, cases[component], int(args[2]) if len(args) == 3 else 200)
        mounted = display(component, data)
        print(f"{component}: {len(data['items'])} games, {len(mounted)} display candidates")
    return "PASS: component shape and offline selection"


if __name__ == "__main__":
    sys.exit(cli(main, "components.py [COMPONENT [RESPONSE.json [HTTP_STATUS]]]"))
