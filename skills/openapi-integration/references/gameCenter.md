# gameCenter · dynamic lobby

Load the dedicated lobby slot with the standard signed GET at entry, or cache its URL for at most one day within the same scope. A valid response has `total=0`, empty `items` and a full `data.hall_url`. Render the customer's entry against that response even with zero games. Preserve the original URL, including fragment and request information. Never build a lobby from a game URL or a stale domain. Treat a missing or unsafe destination as unavailable and offer a controlled refresh.

Show and click use this lobby's `slot_id` and fixed `content_ids="game_center"`. Keep the displayed response identity when reporting. Do not infer child game impressions from opening the lobby. A separate static site link or a history title needs its own agreed attribution. No `vplay`.

**Check** visible button, single click, valid [navigation](navigation.md), close/back, site switch, unavailable lobby and double tap. The Android and iOS sample clients implement this placement. See [Android](platforms/android.md) and [iOS](platforms/ios.md).
