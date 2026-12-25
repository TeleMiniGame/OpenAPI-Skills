# bigCard · one visible card

Request its own `slot_id` once without paging. Accept zero, one or two distinct items. Use the first as primary and the second as a spare. Respect the host design and reserve an aspect-correct area until an image decodes. For a cover try `detail.banner` then `big_icon`. For the strip resolve `icon` (string or object URL) or `small_icon`. Preserve the complete image URLs. In `composited` mode keep the baked lower-right badge visible.

On cover failure select the spare and swap title, image, link, content ID and click handler atomically. An old asynchronous image completion cannot overwrite the new binding. Collapse or show the customer's empty state if no usable candidate remains. A preloaded spare generates no events.

**Check** primary success, primary image failure, both failed and recycled views. Observe one [show](reporting.md) for the visible card, a single click and [open](navigation.md) for the same actual game. No `vplay`.
