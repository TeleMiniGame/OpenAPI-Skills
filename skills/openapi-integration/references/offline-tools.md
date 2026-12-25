# Offline protocol checks

Run these checks from the Skill directory with Python 3.10+ and its standard library. They use synthetic data only, read files without executing them, and have no network mode. Use `python3` if needed. For scripts launched elsewhere, quote the full script path. Input paths are relative to the working directory. For local configuration and repository inspection see [configuration](configuration.md).

```sh
python -B scripts/protocol.py vectors
python -B scripts/components.py
python -B scripts/components.py longBanner
python -B scripts/events.py
python -B -m unittest discover -s tests -p "test_protocol.py"
python -B -m unittest discover -s tests -p "test_components.py"
python -B -m unittest discover -s tests -p "test_events.py"
```

Each script supports `--help`. Exit 0 means the requested checks passed. Exit 1 identifies a failed validation. Exit 2 indicates a usage, file or parsing error. Check the field group or case number, correct the synthetic input or integration, then run again. Input files use UTF-8 JSON with unique keys and a local 4 MiB limit. Use only invented IDs, addresses and signing inputs. Keep private traces and real credentials out of these fixtures, command arguments, logs and chat.

## Compare a signer

[signatures.json](../assets/fixtures/signatures.json) contains nine fixed examples. Their expected digests were calculated with Node SHA-256 and separately selected ordered fields. The [Python checker](../scripts/protocol.py) sorts fields independently. The [Node tests](../tests/backend.test.mjs) also check the same data. Never regenerate expected values with the signer under test.

Read each case's `kind`, raw `params`, integer `ts` and synthetic `api_key`. Compare your lowercase hex result with `expected` in memory. For the reverse check, put your application's synthetic digest in `expected` on a **copy** of one object or an array and run the following command.

```sh
python -B scripts/protocol.py check "my cases.json"
```

A case can include excluded headers, event path metadata and empty values to test selection. The numeric zero case tests hashing a supplied value. Omit unset optional numeric defaults when preparing real requests. The `prepare` helper and [wire tests](../tests/test_protocol.py) illustrate encoding and the separation of headers, path, query and JSON. Never log its return value. See [authentication](authentication.md) for compatibility details.

## Check a component response

[components.json](../assets/fixtures/components.json) maps each of the nine names to a complete test envelope. Save **one** envelope from a local mock in its own file, including `code` and `data`. The optional last argument is the HTTP status, default 200.

```sh
python -B scripts/components.py historyGames "my response.json" 200
```

The [checker](../scripts/components.py) validates the documented snake_case shape, caps, IDs, HTTPS link syntax, totals and component-specific fields. It counts display candidates before real visibility. An empty successful game list can still have a lobby entry. It cannot confirm allowed site ownership, actual media loading or playability. Review customized fields separately.

The [behavior tests](../tests/test_components.py) replay asset failures, history refresh and a local paging counterpart. The sample client allows one retry per failed read, one session restart, and stops after three consecutive pages without progress. These are example limits. See [gameFlow](gameFlow.md) and [historyGames](historyGames.md) for the required invariants.

## Check an interaction trace

Adapt [events.json](../assets/fixtures/events.json) to describe one synthetic visit. Supply the visible state independently of the payload you are checking. Run the [event checker](../scripts/events.py) on the array.

```sh
python -B scripts/events.py "my events.json"
```

| Evidence in each record | How to fill it |
|---|---|
| `component`, `slot_id`, `request_id` | Source placement and response. Optional `instance` distinguishes simultaneous mounts. Keep it stable across rebinds. |
| `visible` | Map genuinely visible content IDs to positive integer positions. Include the replacement game at its actual position. Use `game_center` for the lobby. |
| `event_id`, `body` | Path event and exact JSON body. Use one slot per batch, aligned positions when supplied, and explicit positions for threeCards. |
| `expected_session_id` | Optional independent expectation. For a JS SDK equivalent, set it to the response ID. Omit if no session check applies. |
| `action`, `played` | One stable action label per click or actual playback interval. For vplay also set `played` to true and include all three millisecond fields in the body. |
| `sdk_auto`, `sender` | Default false and `host`. When true, use `sdk` for show/click and `host` for vplay. |
| `status`, `response` | HTTP status (default 200) and mock receipt. Match `data.received` to the submitted content count. |

The checker enforces a conservative one-show-per-visible-game policy within a placement visit. Separate independent visits. The [interaction tests](../tests/test_events.py) cover hidden views, duplicate gestures, playback, replacement cards, opening failures and mock report errors. A passing trace establishes internal consistency only. Verify actual dispatch, receipt and subsequent attribution separately using the [reporting guide](reporting.md).
