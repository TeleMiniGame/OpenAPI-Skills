# historyGames · local recents

Maintain recents locally in the authorized environment, merchant, site and user scope. Record actual game selections under the host's policy, never mere exposures. Do not store API keys. Switching accounts must not reveal a previous visitor's history.

Send one `app_ids` query value with comma-delimited IDs, at most **4096 raw UTF-8 bytes** and **20 distinct IDs**. Sign the exact unencoded string including duplicates, spaces and order. Validate a separate copy. Split on commas, trim each ID, permit only ASCII letters, digits, underscore, hyphen and dot. Reject empty segments, standalone `.` or `..`, slashes and oversized input. Deduplicate using first occurrence for comparison. For example, ` b,a,b ` resolves in the order b then a. Preserve the original when [signing](authentication.md).

An omitted, empty or whitespace-only value can succeed with no games and both `hall_url` and `history_url`. Authenticate normally. On success keep the returned available items in order, 0–20 with actual total, no reserves or continuation. Preserve both URLs byte-for-byte. A My Games entrance can use the hall when there is no local history and the history page when there is. The JS SDK may hide an empty local list before making any request.

Prune missing records only from the queried set after a complete, valid, unfiltered refresh for the same scope and still-current generation. Retain history on transport/JSON/business failure, partial responses, excluded orientations or concurrent local updates. Do not treat a failed image as a deleted game.

**Check** duplicate IDs, invalid input, byte boundary, empty URLs, unavailable games, filtered refresh and user switching. Show and click apply to actual displayed games with the history slot. Do not invent content IDs for history-page navigation. No `vplay`. See [navigation](navigation.md).
