# newGames · ordered releases

One signed GET for this placement returns 0–100 eligible items. There are no reserves or continuation. Omit paging, count, sort and history fields. Accept any length in range and `total` equal to the array length. Respect server order, including when the host virtualizes or reveals the list progressively.

The order is newest first by original first production release in milliseconds. Exact ties use ascending game ID and unknown dates appear last. `detail.new_game_published_at` contains **Unix seconds** or `null`. Show a localized date if known. Hide the date for unknown values. Never sort again by the rounded seconds or shuffle. Avoid old two- or four-item truncation.

**Check** 100 received and only two visible produces exactly two eligible show records. Scroll and rebind without double counting. Click the last item and verify its own ID, URL and request. No `vplay`. A successful empty array is a valid empty state. A 503 leaves the previous same-scope successful content available for controlled recovery. See [reporting](reporting.md).
