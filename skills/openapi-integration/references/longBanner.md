# longBanner · one responsive placement

Use the long banner's own slot. **One request** can supply up to two distinct games, primary then backup. Keep `detail.banner` as a string. Inspect each game's `detail.banner_variants` array of integer `width`, integer `height` and string `url`. Match dimensions rather than assuming an index.

| Source size | Example layout decision |
|---|---|
| 720 × 90 | Slim 8:1 strip |
| 746 × 90 | Wider slim strip |
| 750 × 200 | Taller promotional area |

Pick a supported size for the measured area. Contain the selected image, preserve corners and map taps to the actual image. On resize reselect from the response. If a candidate lacks a usable matching variant or its image fails, try the next game. Clear the view if all fail. Keep the original URL with all processing parameters.

For `composited` display the returned image once. In `overlay` mode draw that game's `detail.m_icon` at 4.03% of the displayed image width, preserving its ratio, flush to the lower-right image edge with zero inset. Verify a single complete badge after resizing.

**Check** two games × three sizes still yield one displayed game and one eligible [show](reporting.md). A changed source size alone creates no new exposure. On fallback use the backup's actual ID, link, slot and original response attribution. One click opens that game. No `vplay`.
