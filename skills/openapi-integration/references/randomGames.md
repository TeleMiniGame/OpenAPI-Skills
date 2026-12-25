# randomGames · single discovery list

Use a dedicated HTTP slot. The referenced JS SDK has eight methods and no `randomGames` method. Use a separate HTTP placement on a site with SDK-owned sections. For an Android SDK placement follow its own SDK guide.

Request a single list without `app_ids`, paging or a previous `request_id`. Accept 0–20 eligible games, `total` equal to returned items, no reserves. Keep the returned order. Results can overlap or repeat on refresh. A deliberate refresh starts a new request and returns its own attribution. Never append it as a continuation or repeatedly query for uniqueness. Handle odd counts, empty state and failed images without fake duplicates.

**Check** each rendered entry uses the matching thumbnail, game ID and link. Scroll without turning a swipe into a click. Only visible entries generate show. Verify one click and one open, even if the same game occurs in a neighboring slot. No `vplay`. See [reporting](reporting.md).
