# Design

Pixel's Afterimage spec is `design/ui-v0.3.md`, with mockups in this folder and coordinates in
`design/tools/ui_v0_3_mockup.py`. v0.3.1 implements it through `Theme::CURRENT` and the renderer
(`crates/leonida-menu/src/theme.rs`, `paint.rs`). A Dots-font preview from this box is
`design/ui-v0.3.1-preview.png` (the game on Windows uses Segoe UI Black for the wordmark).

Defaults (open questions were skipped, so these are final): menu top right with a Menu side setting;
controller tabs on LB/RB, RB firing on release if Left was not held; letter-jump on pad Y; typable
keys withheld while a searchable page is open (the live field is always focused); panel opacity 90%
with an 80-100% setting; header wordmark GHST; Character uses the real 860-ped NativeDB catalog.

Differences from the spec that the immediate-mode renderer (or this port) does not match exactly:

- Search typable keys are withheld for the whole searchable page, not a separate focus state.
- Carried-weapon chips are not shown (there is no query for what is currently carried).
- Selection echo blends the full selected row, so echo text is slightly tinted; the spec wanted
  unselected text on the echo plate.
- Some motion (switch-knob slide, tab/list slide fades, footer text rise, a pressed plate while
  Enter is held) is approximated or skipped. A 6 ms paint budget forces Reduced motion for that
  session. Opacity scales token alphas relative to the 90% default.
- Linux previews use the Dots bitmap font, not Segoe UI.

v0.4.0 adds only the star badges (green: new and checked; orange: new or fixed, to test) after a row's name and
on its tab; `design/ui-v0.4.0-preview.png` is written by the same ignored test (`app.rs`).
