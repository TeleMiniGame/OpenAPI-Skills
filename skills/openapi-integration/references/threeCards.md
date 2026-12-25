# threeCards · up to three visible positions

Load once for the placement. Keep the first three available games as primaries and the next three as a shared spare queue. Use a card's `flash` then `banner` as appropriate, maintaining aspect, title readability and hit area. For `composited` artwork never redraw a badge or trim processing parameters. Verify the actual lower-right badge on narrow screens and fallback images. Do not reproduce SDK-specific masks or cropping.

For each failed card claim at most one unused spare at a time, in order, until a usable image resolves. Bind the spare to the **same displayed position**. Handle fewer than three cards without duplicate fillers. Drop late results after refresh. Decide refresh timing with the host.

**Check** failure at position 2 substitutes the fourth game. If only positions 1 and 2 are visible, send the primary and replacement IDs, `position="1,2"`, and that slot's attribution. A tap on the replacement sends its ID and `position="2"` once and opens its link. Sign the position string. No exposure for unseen reserves or hidden cards. No `vplay`. See [event batching](reporting.md).
