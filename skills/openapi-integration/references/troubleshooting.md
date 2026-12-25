# Triage without live traffic

Start with the affected placement, owner (HTTP or SDK), client version and operation. Inspect only the requested scope. Reproduce offline with [fixtures and validators](offline-tools.md). Keep wire values in the customer's process.

| Observation | Distinguishing check and response |
|---|---|
| No request | Check actual mount, consumed environment, missing slot, canceled binding, SDK cache and hidden/local history state. Avoid duplicate loaders. |
| Browser rejects request | Inspect secure context, preflight vs GET vs POST, CSP and redirect. Record only origin, method, status, blocked directive and missing header names. See [Web](platforms/web.md). |
| HTTP 2xx but no content | Inspect business code, data shape, field names and component. `gameCenter` uses a lobby link even with zero games. Separate empty inventory from media failure. |
| `400` | Check integer page/size, stale session size, repeated keys, component type, history delimiters and UTF-8 byte count. Restore the original size or start over explicitly. |
| `401` / `403` or invalid signature | Compare the [fixed vectors](authentication.md), seconds vs milliseconds, original strings, omitted values, signed position, field set, environment and string merchant ID. Distinguish an unavailable account key from a digest mismatch. Never print inputs. |
| `404` or `500` unavailable slot | Reconfirm type, state, merchant, environment and site with the account owner. Do not try unrelated IDs. |
| `500` explicitly identifies paging session expired or invalid | Follow [bounded session recovery](gameFlow.md). A generic server error does not prove expiry. |
| `503` new game data unavailable, timeout or invalid JSON | Retain same-scope good state. Offer a bounded retry, cancel obsolete loads and avoid deleting local history. |
| Duplicate items / missing last page | Inspect page offset, immutable filters, active request identity, accepted total and concurrent triggers. Deduplicate per session and honor server order. |
| Double exposure or missing click | Compare actual visibility and content identity against [sender ownership](reporting.md), page cycle, stale closures and duplicate gestures. Check receiver count separately. |
| No show after a dialog closes | Check foreground state, center hit target and a fresh continuous dwell for each visible mount. Check the host dialog and neighboring placements. Verify pending timers stop on cover and disposal. Keep prior deduplication. |
| Game links blocked | Compare the returned item count with the usable count. Check the HTTPS origin including port against `gameOrigins` and validate URL syntax locally. Preserve the allowlist. Keep rejected URLs and parameters out of logs. |
| Game fails after a click | Verify the exact original destination locally, gesture timing, CSP/frame permissions and lifecycle. Keep reporting failures separate from navigation errors. |

When escalating, include only alias, stage, time, counts, codes and match flags. For read-only requests return findings and reproducible checks with no project edits.
