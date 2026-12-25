# Acceptance in a customer project

Version **1.0.1**, last checked **2026-12-24** using the MiniGame OpenAPI V4 Component Integration Guide (component and event sections), the [official JS SDK revision](https://github.com/TeleMiniGame/OpenAPI-JS-SDK/tree/cbf74ab884a7f3bcfd2c8283952a5166ee2058ef) and [Android SDK revision](https://github.com/TeleMiniGame/OpenAPI-AndroidSDK/tree/a87ea67b10228d0a6c7446afca9cceaea04a23f6). Validate the actual installed SDK when adapting an existing app. The skill is a self-contained Markdown directory. Verify how the customer's tool discovers skills separately from reading this file by path.

## Offline commands

Run in the copied Skill root, including folders with spaces. Python 3.10+ standard library, Git and Node 20.3+ suffice for the first group. The configuration tests use disposable Git indexes.

```sh
python -B scripts/protocol.py vectors
python -B scripts/components.py
python -B scripts/events.py
python -B -m unittest discover -s tests -v
node --test tests/backend.test.mjs
```

Use [input formats and exit codes](offline-tools.md) for focused checks. For the local static demo run `node scripts/web_mock.mjs`, browse to http://127.0.0.1:4173/ and stop with Ctrl+C. A static file server and separate loopback test peer are included. Neither performs server-side signing for the browser. See [Web](platforms/web.md) for the alternate static-server command.

```sh
node tests/browser.mjs
node tests/browser.mjs --sdk "/path/to/official JS SDK checkout"
python -B tests/native_android.py --android-jar "/path/to/android-36/android.jar"
```

The optional browser tests require locally resolvable Playwright for Node, Chrome/Chromium and loopback access. The second test adds SDK behavior checks using an existing checkout. The Android test requires JDK 17. See [Android](platforms/android.md) for the JVM-only option and [iOS](platforms/ios.md) for the Apple toolchain command. Any nonzero result is an incomplete or failed check. Fix the indicated prerequisite or component and rerun. Never treat a missing target runtime as a pass.

The [Web regression cases](../tests/web_flow.mjs) run as part of both browser commands. Check a site dialog, two visible placements, nonmodal overlap, brief interruptions, native close and disposal. Verify zero shows while covered and one per eligible placement after a fresh dwell. Compare empty, blocked and partially usable responses. Check the original position and receipt for the usable game. On a real site also switch tabs while a dialog is open and confirm no background or repeated shows.

## Evidence by placement

Record an alias and a pass, failure, unverified or inapplicable status for each row. Only report sanitized facts.

| Layer | Evidence |
|---|---|
| Scope and config | Intended project, variant, environment and slot type match. Existing SDK, loader, event owners and other screens preserved. Private files ignored. |
| Protocol and build | Signature vectors match an independent implementation, negative controls fail, cancellation and malformed responses handled. Record the actual compiler or interpreter used. |
| Rendering | Check real dimensions, media success, M badge, safe areas, loading, empty, failed assets, narrow screens and return state. Test hidden → visible, recycle and rapid navigation. |
| Network | Observe decoded request field names, matching scope and counts locally. For browsers verify preflight, GET and JSON POST, secure context, offline, CSP and CORS refusal. |
| Event receiver | Count qualified items per instance, verify position and session mapping. Confirm a single activation, actual navigation and error-independent opening. Verify positive playback intervals on video. |
| Live receipt | Only if separately authorized, record transport and business result and the received count at the designated service. |
| Attribution | Only a matching authorized downstream record establishes final attribution. An SDK callback, screenshot or successful mock cannot establish it. |

Exercise a changed size, expiry and repeat scroll for gameFlow; 100 returned and two shown for newGames; one visible of two candidates with three sizes for longBanner. Verify gameCenter with no items, filtered history, overlapping random refreshes, broken primaries and failed statistics. Recheck existing host actions and unselected placements. See [triage](troubleshooting.md).

For example, report “Home flow · mock · 2 visible, 2 received, 1 click, popup opened, live receipt and attribution unverified.” 中文可写“首页信息流，本地模拟服务收到两条曝光、一次点击。正式回执与后台归因未验证。”
