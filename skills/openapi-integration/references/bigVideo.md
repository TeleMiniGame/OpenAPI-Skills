# bigVideo · video with one spare

Use a dedicated slot, first game plus one fallback. Load the poster (`banner`, then `big_icon`) and validate `detail.video`. Rebind all identity and media together on failure. A blocked autoplay is a request for a user gesture, not successful playback. Prefer muted inline playback while visible, with play/pause controls. Pause for scroll-away, background, navigation, covered dialogs and teardown. Release media listeners and the decoder on reuse.

With `composited`, a poster already carries the badge. While the actual video is visible draw the official `detail.m_icon` once, aspect-correct at the lower right of the video. Hide that overlay when restoring the poster. Respect the approved design and inspect its unobstructed size. If badge or video material is unusable, keep an eligible cover or try the spare. Do not substitute a made-up badge.

**Check** exposure only after visible display. Opening the game sends `click`. Track playback independently. Record positive epoch milliseconds at actual playing and stop, plus elapsed playing milliseconds. Finalize once per interval, including when pause and ended both arrive. Buffering, failed starts and time spent paused must not inflate duration. Do not synthesize `vplay` on a click. An SDK `vplay` callback with `durationMs` can feed a single host sender. See [reporting](reporting.md).
