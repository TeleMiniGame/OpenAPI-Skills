# gameFlow · session paging

Keep an independent state per environment, site, merchant, placement and relevant filters. Keep language, country, orientation, user and request context stable. A customer grid can have any appropriate column count. API page size and displayed row count are independent.

| Action | Request and state |
|---|---|
| Start | `page=1`, no old `request_id`. Optional `page_size` is an integer 1–50. Omitted means 10. Sign it only when sent. Capture the returned opaque ID, size and total. |
| Continue | Increment page only after accepting the previous response. Send the same `request_id` outside the signature. Omit size to inherit or send and sign the original value. Verify the returned ID before appending. |
| Size conflict | Business `400`. Keep the existing session and retry with the old size or omit it. For a deliberate size change begin a new first page. |
| Expired or invalid | Recognize the documented `paging session expired, please request from page 1` or `paging session invalid, please request from page 1` with code 500. The session lasts about 60 minutes. Restart once from page 1 without the old ID. Replace the list and seen set together. On recurrence stop and offer a user retry. |
| Transport failure | Preserve accepted rows and page number. Retry the same pending page with a fresh timestamp only within a bounded policy. Other server errors do not justify automatic restarts. |

Use a single in-flight continuation per list. On filter changes cancel the load and invalidate its generation. Recheck generation after decode and before mutation. Deduplicate returned IDs within this session while preserving server order, custom positions and original page indexes. Keep prior positions for [attribution](reporting.md). Never re-rank. A typical position is `(page - 1) * effectiveSize + sourceIndex + 1`.

The available total can shrink. Validate page lengths, use the current total, and stop at `page * size >= total` or an empty terminal page. Do not infer a next page from a full screen. Bound consecutive no-progress pages. With an inconsistent ID or impossible bounds reject the page rather than merge unrelated results. The official JS SDK revision checks a stable total more strictly and can surface an error on change.

**Check** 135 at 50 yields 50/50/35. At 20, page 2 may omit size. Exercise conflict then valid continuation, expiry, short final page, rapid scroll, duplicate results, shrinking totals, back navigation and an obsolete response arriving late. Only visible games earn show and only actual activations earn click. No `vplay`.
