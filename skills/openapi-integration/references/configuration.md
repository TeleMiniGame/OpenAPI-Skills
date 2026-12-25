# Configuration and discovery

Inspect the intended app root and its local rules. From this Skill folder run the following with Python 3.10+ and Git, replacing the quoted sample path. Use placement names, never credential values, as arguments.

```sh
python -B scripts/inventory.py "/path/to/customer project"
python -B scripts/check_env.py "/path/to/customer project" --components bigCard:HOME bigCard:DETAIL gameFlow
```

[Inventory](../scripts/inventory.py) lists relative file names, line numbers and known symbols. It skips linked directories, dependencies, generated folders and large/binary sources. Trace the actual app entry, host, route, environment selector, HTTP/SDK helpers, component mount and teardown, event owner, navigation and tests. Treat matches as leads. A missing match cannot rule out a wrapper. Review paths locally before sharing.

[The checker](../scripts/check_env.py) reads only the chosen root's `minigame.env` as UTF-8 text. It emits key names, line numbers and status. `0` with `ready=true` means fields and local protection passed. `2` means incomplete fields, syntax/usage or protection issues. Other nonzero status means the check failed. Inventory returns 0 on completed scan, 1 on unreadable paths, 2 on usage errors. Keep working offline if blocked.

## Local setup

Reuse a complete approved configuration source. Never combine partial files, customer accounts, sites or environments. The [blank sample](../assets/minigame.env.sample) follows the Android convention. Only on explicit initialization run

```sh
python -B scripts/check_env.py "/path/to/customer project" --init --components gameFlow
```

This adds a missing `minigame.env.sample` and appends a missing `/minigame.env` ignore rule. An incomplete result is expected. The owner copies the blank sample locally to `minigame.env` only if absent, then fills it privately. Keep both the private source and nonpublic files outside a static server's document root. Never serve a whole project containing private files. Use one literal `KEY=value` per line, full-line `#` comments, no quotes, substitutions, inline comments, exports or shell evaluation. The host configuration layer reads values directly. The checker never injects them.

| Field | Mapping |
|---|---|
| `UNITE_CLIENT_ID` | Merchant `client_id` → JS `clientId` → header `x-md-global-cid`. Keep all decimal digits as text. |
| `UNITE_SECRET_KEY` | Merchant API key → `apiKey`. Local signing input only. |
| `UNITE_ENVIRONMENT` | Explicit `test` or Android `DEV` → sandbox pair. `prod` or `PROD` → production pair. No implicit switch. |
| `UNITE_*_SLOT_ID` | Platform-generated `slot_id` → instance `slotId`. Use `HALL` for gameCenter. See the sample for every component. |
| `UNITE_BIG_CARD_SLOT_ID__HOME` | Select with `bigCard:HOME`. Use distinct aliases for separate placements. No fallback to another position. |

Obtain the matching merchant, site, slot type and environment mapping from the [partner platform](https://business.minigame.com/). Some accounts share IDs across environments. Verify the assignment in each environment before reuse. A successful check cannot establish service permissions. Pass user identity separately from host state.

Git must report `ignored` for an untracked private file inside a repository. For `tracked`, stop local credential use and refer index/history review and exposed-key rotation to the owner. For `not-ignored`, fix the active ignore rule and recheck. For `unknown`, verify the project root, Git executable, worktree and index access. A confirmed `outside-repo` has no Git protection. Recheck before moving or initializing Git.
