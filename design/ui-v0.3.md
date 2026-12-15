# GHST Trainer UI v0.3: "Afterimage"

Design handoff for Hal. Author: Pixel. Date: 2026-12-01 (ET). Written against the repo at v0.3.0 (`5260c90`; first drafted on v0.2.3). Status: proposal for acedeeno's approval; Pixel changed nothing in `crates/`.

Files (all in `design/`):

| File | What |
|---|---|
| `ui-v0.3.md` | this spec |
| `ui-v0.3-mockup.png` | Player page over a bright sunset scene, 1920x1080. Shows toggles on/off, slider active, disabled row, selection echo, scrollbar, error footer with countdown |
| `ui-v0.3-mockup-character.png` | Character page, search `mar`, 14 of 412 results, match highlight, "Current" chip, success footer |
| `ui-v0.3-mockup-character-typing.png` | same, 600 ms after a keystroke (glow ring, solid caret) |
| `ui-v0.3-mockup-character-empty.png` | no results: empty state |
| `ui-v0.3-mockup-weapons.png` | Weapons page: live search field, On me / On floor segmented control, group headers, "Carried" chip, disabled row |
| `ui-v0.3-states.png` | every component state, footer kinds, hint bars, tabs, icons, wordmark, palette |
| `tools/ui_v0_3_mockup.py` | Pillow script that draws all PNGs from primitives only (`python3 tools/ui_v0_3_mockup.py design/`) |

Mockup caveats: fonts are stand-ins (Selawik = metric-compatible with Segoe UI; Archivo Black for the wordmark). Ped, weapon group and result names are placeholders (the real ped list is not in the repo yet). Counts like "14 of 412" are example numbers, not real catalog sizes. The backgrounds are original art drawn in code.

---

## 1. What the renderer is (read from the repo: v0.2.3 code plus v0.3.0 changes)

- `crates/leonida-menu/src/paint.rs`: the menu is **painted on the CPU into two RGBA layers** (every row unselected, every row selected). `ghst-trainer/src/overlay.rs::compose` shows the selected layer inside the highlight band, then `UpdateLayeredWindow` shows it as a click-through, no-activate, per-pixel-alpha tool window at the **top right** of the game's client area (`place()`). Repaint happens only when the `View` changes (or every 500 ms).
- Drawing primitives that exist: `Canvas::fill` (flat rect), `outline`, `banner` (the only gradient), `text` (glyph alpha blend), `arrow` (triangle). There is no rounded rect, circle, line, or general gradient yet (section 12 lists them).
- Fonts (`gdi.rs`): nothing is shipped. GDI rasterises **Segoe UI** (Body), **Segoe UI Semibold** (Bold) and **Segoe Script** (banner) at run time into **ASCII 32-126 atlases**; if missing, the built-in 5x7 dot font is used.
- Layout today (1080p): 432 px wide, 108 px script banner, 36 px rows, 11 rows visible, scroll-arrow bar, help box. Colours: purple banner `#7C3AED`, selected row purple `#6D28D9`. Anchored top right at 28 px.
- Structure today: Main menu list -> sub pages (stack, Backspace goes back). `Kind`: Submenu, Toggle, Number, Choice, Action. Footer = the item's help, or the backend's answer, amber when `footer_warns`. The footer message clears when the cursor moves.
- Input (`input.rs`): F4 toggle; arrows or numpad 8/2/4/6; Enter or numpad 5 select; Backspace or numpad 0 back; pad d-pad, A, B; RB + d-pad Left toggles. Up/Down/Left/Right repeat (320 ms delay, 75 ms rate, 35 ms after 1.6 s).
- Pages in `tree.rs`: Spawn vehicle (all vehicles), Boats, Aircraft, Player, Vehicle, Weapons, World (+ Weather, Time of day, Teleport sub pages), Settings.

**What v0.3.0 already added** (Hal, same day): `theme.rs` (`Theme::CURRENT` holds today's purple colours, sizes and the key-repeat timings; paint and input read it), `Page.searchable`, `View.search: Option<String>`, `Input::Type(char)`, live type-to-filter (letters/digits/space/minus go to the filter, are withheld from the game while a searchable page is open, Backspace edits, Backspace on an empty filter goes back), `peds.rs` catalog, searchable Character, Spawn vehicle, Boats, Aircraft and Weapons pages. This spec builds on that: the search **field is always live** on those pages, there is no separate "typing mode".

v0.3 of the look replaces the banner + main-menu list with **icon tabs** and keeps the two-layer painting idea (it is what makes the echo animation cheap, see 9 and 12).

---

## 2. Concept

**Afterimage.** A ghost is what is left behind. Every focused thing in GHST leaves a faint echo:

1. **Selection echo (the one memorable thing).** The row you leave keeps a fading glass plate for 260 ms. Hold Down and a comet trail of plates fades behind the cursor.
2. **Wordmark.** `GHST` in heavy type; its last 9 px are sliced off, tinted ghost-cyan and pushed 3 px right, like a frame that did not finish materialising.
3. **Ghost mark.** A small ghost glyph with a dimmer copy offset behind it.
4. **Character icon.** A solid bust with an offset outline echo.

Everything else stays quiet: a cold blue-black glass panel, one cyan accent ("ecto"), one warm light ("sodium") for matches and warnings, bone-white text. Different from VIper on purpose: icon tab strip instead of a purple script banner, floating glass selection plate instead of a solid purple bar, rounded 14 px panel, pill switches, no purple anywhere, no script face, no copied art or names.

---

## 3. Palette (tokens)

Straight RGBA, alpha as 0-255 byte in the Rust column. Backing alpha is deliberately high (0.90) so busy scenes cannot wash out text.

| Token | Hex | Alpha | Rust `[u8;4]` | Role |
|---|---|---|---|---|
| `ink-top` | `#0D1520` | .90 | `[13,21,32,230]` | panel backing, top of vertical gradient |
| `ink-bot` | `#080D14` | .90 | `[8,13,20,230]` | panel backing, bottom |
| `head-top` | `#122033` | .94 | `[18,32,51,240]` | header band top |
| `head-bot` | `#0B1320` | .94 | `[11,19,32,240]` | header band bottom |
| `ink-deep` | `#070C13` | .94 | `[7,12,19,240]` | footer, hint bar, section bar (at .55) |
| `raised` | `#121B28` | 1.0 | `[18,27,40,255]` | search field, segmented control, keycaps |
| `edge` | `#2B3A4F` | .90 | `[43,58,79,230]` | panel 1 px outline, dividers |
| `stroke` | `#6E839D` | 1.0 | `[110,131,157,255]` | control outlines (switch off, keycap, segmented, idle search) |
| `bone` | `#E8F0F8` | 1.0 | `[232,240,248,255]` | primary text |
| `white` | `#FFFFFF` | 1.0 | `[255,255,255,255]` | selected-row text, slider thumb, input text |
| `mist` | `#A8B8CA` | 1.0 | `[168,184,202,255]` | secondary text, inactive tab icons, counters |
| `placeholder` | `#8FA1B6` | 1.0 | `[143,161,182,255]` | search placeholder |
| `fog` | `#8497AD` | 1.0 | `[132,151,173,255]` | disabled text and icons |
| `ecto` | `#6FF2DE` | 1.0 | `[111,242,222,255]` | accent: focus bar, switch on, slider fill, active tab, success, caret |
| `on-ecto` | `#04120F` | 1.0 | `[4,18,15,255]` | text/glyphs on ecto fills |
| `sodium` | `#FFB84D` | 1.0 | `[255,184,77,255]` | match highlight, warning, disabled-selected bar |
| `signal` | `#FF6B7A` | 1.0 | `[255,107,122,255]` | error |
| `off-track` | `#33445B` | 1.0 | `[51,68,91,255]` | switch off fill |
| `knob` | `#C5D2E0` | 1.0 | `[197,210,224,255]` | switch off knob |
| `track` | `#5C728D` | 1.0 | `[92,114,141,255]` | slider track |
| `shadow` | `#000000` | .60 | `[0,0,0,153]` | text shadow, drawn at (0,+1) |
| `ring` | `#000000` | .35 | `[0,0,0,89]` | 1 px outer ring around the panel |

Derived (alpha over the panel):

| Name | Colour | Use |
|---|---|---|
| `plate` | `ecto` at .16 + 1 px `ecto` outline at .50 | selected row |
| `plate-pressed` | `ecto` at .30 | Enter held |
| `plate-warn` | `sodium` at .16 + outline .50, bar `sodium` | selected row that is disabled |
| `echo` | `plate` x weight (starts .30) | row just left |
| `match-chip` | `sodium` at .34 + 2 px `sodium` underline | search match |
| `status-tint` | kind colour at .14, 4 px left stripe at 1.0 | footer message |
| Pad glyph colours | A `#7BD88F`, B `#FF8A8A`, X `#7DB7FF`, Y `#FFD66B`, letter in `on-ecto` | hint bar |

**Contrast, computed with the WCAG 2.x relative-luminance formula** (panel at 90% over a white scene = worst case `#222830`; a black scene in brackets):

| Pair | Ratio | Needs |
|---|---|---|
| `bone` on panel | 12.9 (16.8) | 4.5 |
| `mist` on panel | 7.3 (9.6) | 4.5 |
| `fog` (disabled) on panel | 5.0 (6.5) | 4.5 kept on purpose: dimmed rows carry the reason |
| `placeholder` on `raised` | 6.6 | 4.5 |
| `white` on selected plate | 9.8 (13.5) | 4.5 |
| `white` on pressed plate | 6.5 | 4.5 |
| `mist` on selected plate | 4.8 | 4.5 |
| `bone` under `match-chip` on selected plate | 4.5 (5.5) | 4.5 |
| `ecto` on panel | 10.9 | 3 |
| `signal` on panel / on its footer tint | 5.4 / 5.2 | 3 |
| `bone` on error / warning / success footer tint | 12.4 / 11.2 / 10.6 | 4.5 |
| `on-ecto` on `ecto`, on `sodium` | 14.1, 11.1 | 4.5 |
| `stroke` (control outline) on panel | 3.8 (5.0) | 3 |
| `track` on panel | 3.0 | 3 |
| `knob` on `off-track` | 6.5 | 3 |

---

## 4. Layout, anchoring, scale

All px are at a 1080-line picture. **Scale rule:** `s = picture_height / 1080 * MENU_SCALE` (existing `scale_for`). Every size, gap, radius and font px below is multiplied by `s` and rounded to whole pixels; strokes are `max(1, round(t*s))`. Never go below a 16 px body font: clamp `s` to at least 0.73 (22 px x 0.73 = 16). Positions are anchored, never absolute: **top right of the game's client rect, 40*s in from the right and the top** (today's `place()` with a margin). On ultrawide, anchor to the picture's right edge, not the 16:9 centre.

Panel: **480 x 692**, radius 14. Window canvas is 482 x 694 so the 1 px outer ring fits. Stack, top to bottom:

| Block | y | Height | Contents |
|---|---|---|---|
| Header | 0 | 64 | ghost mark, wordmark, status chip |
| Tab strip | 64 | 52 | 9 icon tabs, 52 px cells, 6 px side inset |
| Section bar | 116 | 36 | breadcrumb / page title left, counter right |
| List | 152 | 440 | 11 rows x 40 (VISIBLE stays 11). Character: search field row + 10 results |
| Footer | 592 | 64 | status or help, max 2 lines |
| Hint bar | 656 | 36 | key / pad glyphs |

Placement at 1920x1080: panel x 1400..1880, y 40..732. Settings can switch the side (see 11): `Right` (default) or `Left`. VIctory's F3 panel is top left and its F1 box is middle (overlay.rs comment), so top right is free of VIctory UI. Whether the game's own HUD uses that corner is **not verified**, hence the setting.

Row anatomy (x from panel left): plate 8..466 (radius 8, 2 px inset top and bottom, so a 36 px plate in a 40 px row); focus bar x 13, 3.5 x 20, radius 1.75; label x 28; right content ends at x 452; scrollbar track 4 px wide at x 470, 8 px inset top and bottom, thumb min 24 px (`ecto` .9 on `white` .14).

---

## 5. Typography

Faces are the renderer's existing GDI route (Windows system fonts, nothing shipped, nothing downloaded). Free/open alternative if bundling is ever wanted: Selawik (SIL OFL, metric-compatible with Segoe UI).

| Role | Face (GDI name, weight) | px @1080p | Colour | Use |
|---|---|---|---|---|
| `display` | Segoe UI Black, 900. Fallback: Segoe UI Bold, then dot font | 30, tracking +5 | `bone` / `ecto` slice | wordmark only |
| `body` | Segoe UI, 400 (existing `Face::Body`) | 22 | `bone`; selected `white`; disabled `fog` | rows, input text, empty-state title |
| `help` | Segoe UI, 400 | 20, line 24 | `bone` | footer (new atlas, same face) |
| `label` | Segoe UI Semibold, 600 (existing `Face::Bold`) | 18 | `bone` / `mist` | section bar, chips, segmented, keycaps, hint labels, group headers |

Rules:
- Atlases are **ASCII 32-126 only**: no ellipsis, check, bullet, chevron or arrow characters. Truncate with three periods `...`. All glyphs the UI shows besides text (chevrons, ticks, x, magnifier) are drawn with primitives (section 8).
- Smallest text is 18 px (PC minimum from the game-UI guidance). Do not add smaller text to the panel.
- Baseline for a 22 px label in a 40 px row = row top + 28. Footer lines: baselines at footer top + 28 and + 52 (one line: + 36). Section bar baseline = top + 24.
- Digits are right-aligned; reserve 52 px for slider values.
- Truncate labels at `424 - right_widgets_width - 28` px.
- All text gets the shadow (`shadow` token at (0,+1)), and the panel backing guarantees contrast; do not rely on the shadow.

---

## 6. Spacing and shape tokens

| Token | px |
|---|---|
| `sp-1` / `sp-2` / `sp-3` / `sp-4` / `sp-5` | 4 / 8 / 12 / 16 / 24 |
| `radius-panel` | 14 |
| `radius-plate`, `radius-card` | 8 |
| `radius-field` | 10 |
| `radius-pill` | half the height |
| `stroke-hair` / `stroke-ctl` / `stroke-focus` | 1 / 1.5 / 2 |
| Row / tab cell / hint bar / footer | 40 / 52 / 36 / 64 |

---

## 7. Components and states

"Hover" is **not applicable**: the overlay is click-through and has no pointer. If a pointer is ever added, hover = `white` at .06 fill, no bar (distinct from focus).

### 7.1 List row (all kinds)

| State | Visual |
|---|---|
| Default | no plate, label `bone` |
| Selected / focused | `plate`, `ecto` bar, label `white`; actions show a 10 x 14 `ecto` run triangle at the right edge |
| Pressed (Enter held) | `plate-pressed`, bar 5 px wide, 60 ms in, 120 ms out |
| Echo (row just left) | `plate` at weight .30 fading to 0 in 260 ms; text stays in its unselected colour |
| Disabled | label and icons `fog`, info icon (circle 20 px, "i") at the right edge so it is not colour alone |
| Disabled + selected | `plate-warn`, `sodium` bar, footer shows the reason as a warning |

Group header (Weapons): not focusable, skipped by Up/Down, label `mist` at x 20, 1 px `stroke` .8 rule to the right.

### 7.2 Right-hand widgets

| Widget | Default | Selected | Pressed / active | Disabled |
|---|---|---|---|---|
| **Switch** (Toggle) | 40 x 22 pill, off: `off-track` fill + 1.5 px `stroke`, knob r6.5 `knob` left. On: `ecto` fill, knob r7.5 `on-ecto` right with an `ecto` tick inside the knob | same | knob slides 120 ms | 1.5 px `fog` outline, `fog` knob, no fill |
| **Slider** (Number) | track x 280..392, 6 px, `track`; fill `ecto`; thumb r7 `white`; tick dots r1.5 `bone` .55 when <= 10 steps; value right-aligned `bone` | thumb gets a 2 px `ecto` ring | active (Left/Right held): thumb r9, halo r12 `ecto` .30, value `ecto` | like disabled row; no thumb |
| **Selector** (Choice) | value `bone` + two 8 x 12 triangles in `mist` .55 | triangles `ecto` | pressed side triangle moves 2 px toward its side for 90 ms | value `fog`, no triangles |
| **Segmented** (Choice with <= 3 short options, e.g. Give to) | pill 2 x 92 x 30, `raised` fill, 1.5 px `stroke`; active segment `ecto` fill + `on-ecto` label (24 px high, 3 px inset); inactive `mist` | outline becomes `ecto` | active segment slides 100 ms | `fog` |
| **Chevron** (Submenu) | 5 x 10 stroked chevron `mist` | `white` | | `fog` |
| **Chip** ("Current", "Carried") | 22 px high pill, 1.5 px `ecto` outline, tick + `label` text `ecto` | same | | |

### 7.3 Tabs (9 icon cells)

| State | Visual |
|---|---|
| Default | icon `mist` |
| Current | icon `ecto`, 46 x 40 glass plate (`white` .08 + `ecto` .35 outline), 24 x 3 `ecto` underline 2 px below the plate |
| Pressed | plate `white` .14 |
| Disabled (page has nothing, e.g. Aircraft not available) | icon `fog`, not reachable by Tab |

The page name is not on the tab; it is the first text in the section bar. The tab strip does not scroll (9 x 52 = 468 fits).

### 7.4 Section bar

Left: page title `label` `bone`; in a sub page: `Parent` `mist` + chevron + `Title`. Right (`mist`): `n / N` on normal pages; `shown of total` on searchable pages while a query is typed (`14 of 412`); with no query the total (`412 models`).

### 7.5 Search field (every searchable page: Character, Vehicles, Boats, Aircraft, Weapons)

The filter is **live** (v0.3.0 behaviour): the field is the first row of a searchable page, letters go straight into it, Up/Down move through the results, Backspace erases, Backspace on an empty field goes back. Field 458 x 32, radius 10, inside the 40 px first row (4 px inset); it is never selectable as a row. Magnifier icon at x 20 (`ecto`), text from x 40, a caret after the text, clear button (circle r9 `white` .14 + x, visual only: Backspace does the work) when the query is not empty.

| State | Visual |
|---|---|
| Empty | `raised` fill, 1.5 px `ecto` .60 outline, placeholder `Type to search 412 models` (`placeholder`), caret at the start |
| Has text | same outline, text `white`, caret after the last character, blinking 530 ms on / 530 off |
| Just typed (600 ms after any key) | outline 2 px `ecto` + 3 px `ecto` .22 glow ring outside, caret solid |
| No results | field unchanged, list area shows the empty state, section bar `0 of 412` |

Placeholders: `Type to search N models` (Character, Vehicles, Boats, Aircraft), `Type to search N weapons`.

**Matching:** keep v0.3.0's rule (case-insensitive substring over label and id, space = `_`). Optional improvement: split on spaces and require every word, rank starts-with first. Highlight **every** occurrence of the query in the label: `match-chip` behind the glyphs (24 px high, radius 4) plus a 2 px `sodium` underline so it survives colour blindness. On a new query the selection goes to the first result and scroll to 0.

**Empty state:** list area shows, centred: ghost (44 px, `mist` .55, x-shaped eyes in `ink-bot`), `No model matches "xyzq"` (`body`, query trimmed to 200 px with `...`), `Check the spelling, or clear the search.` (`help`, `mist`), a `Clear search` outlined chip (`ecto`, visual hint for Backspace). Use `No weapon matches ...` / `No vehicle matches ...` on those pages.

**Result row:** label with highlights; `Current` chip at the right on the ped in use; selected row shows the run triangle. Enter applies the model; the footer shows success or the error.

Trade-off to accept: while a searchable page is open, letters and digits are withheld from the game, so the player cannot walk with WASD (v0.3.0 already does this).

### 7.6 Footer status line (64 px, up to 2 lines of 20 px)

Idle = the selected item's help text (`bone`, x 16, no icon). Messages replace the help and get a tint, a 4 px left stripe, a 20 px icon at x 30 and text from x 54 (412 px wide). Longer than 2 lines: cut with `...`; the full text goes to `ghst-trainer.log`.

| Kind | Colour | Icon (primitives) | Lifetime |
|---|---|---|---|
| Help | none | none | while the item is selected |
| Success | `ecto` | filled circle + tick | 4 s |
| Warning (unavailable, with reason) | `sodium` | triangle + bar + dot | while the disabled row is selected; pressing Enter on it restarts a 10 s countdown |
| **Error (action failed)** | `signal` | filled circle + x | **10 s** (see 9). Moving the cursor does **not** dismiss it |
| Working | `mist` | three dots, pulsing | until the result arrives |

An error or warning countdown shows a 3 px bar along the bottom edge that drains left to right over the 10 s. A new message replaces the old one and restarts the timer. Copy rule: say what did not happen and what to do (`Not done: no open water within 40 m of you, so the boat was not spawned.`), no apologies.

### 7.7 Header

Ghost mark about 25 x 30 at x 18 (`bone`, `head-bot` eyes) with a `ecto` .40 copy offset (+6, +2) behind it. Wordmark `GHST` at x 62, baseline 42: top part `bone`, the last 9 px of height `ecto` shifted +3 px right. 2 px line along the bottom edge, `ecto` .85 fading to 0 left to right. Right: status dot r4 + `label` text: `Ready` (`ecto`), `Starting` (`sodium`, dot pulses 1.2 s sine .45..1). Driven by the init stage state that is already logged as `init:` lines. No version in the header (it lives under Settings > About).

### 7.8 Hint bar

Follows the last device used (keyboard until a pad button is seen, and back). Show at most 4 hints; priority Move, Select, Back, Tabs (searchable pages: Type, Move, Select, Erase). F4 is not shown (it is in the README and the first-run toast).

| Context | Keyboard | Pad |
|---|---|---|
| List | `Up Down` Move, `Enter` Select, `Bksp` Back, `Tab` Tabs | d-pad (up/down arms lit) Move, `A` Select, `B` Back, `LB` `RB` Tabs |
| Slider or selector selected | `Left Right` Adjust, `Bksp` Back, `Tab` Tabs | d-pad (left/right lit) Adjust, `B` Back, `LB` `RB` Tabs |
| Searchable page | `A-Z` Type, `Up Down` Move, `Enter` Select, `Bksp` Erase | pad has no typing: show the List row |

Keycap: height 24, radius 6, `raised` fill, 1.4 px `stroke`, `label` text `bone`, width = text + 14 (min 24). Arrow keycaps: 24 x 24 with a 10 px triangle. Pad: A/B/X/Y = 24 px circle in the pad colours; LB/RB = 20 px pill; d-pad = 24 px cross of two rounded rects, active arms `ecto`.

---

## 8. Icons (24 x 24 cells, primitives only)

Each is built from filled/outlined rounded rects, circles, triangles and 1.6-2 px lines. Colours: `mist` default, `ecto` current, `fog` disabled. Reference implementation: `icon()` in `tools/ui_v0_3_mockup.py`.

| Tab | Construction (centre cx, cy) |
|---|---|
| Player | head: circle r4.5 at (cx, cy-5); shoulders: rrect 16 x 10 r5 at (cx-8, cy+1) |
| Character | solid bust at (cx-3, cy+1) scale .85 + outlined bust (1.4 px stroke, alpha .65) at (cx+4, cy) scale .8: the echo |
| Weapons | slide rrect 22 x 6.5 r2; grip rrect 7 x 12 r1.8; trigger guard rrect outline 8 x 6 r2.4 |
| Vehicles | body rrect 22 x 8 r3; cabin rrect 13 x 7 r3.4; two wheels circle r3 |
| Boats | mast rect 2 x 12; two triangle sails; hull rrect 22 x 6 r3 |
| Aircraft | fuselage rrect 5.2 x 22 r2.6; wings rrect 23 x 5 r2; tail rrect 13 x 3.6 |
| Teleport | circle outline r8 (1.9 px), centre dot r2.6, four 2 x 4.5 ticks |
| World | circle outline r10 (1.8 px), equator rect 20 x 1.8, meridian rrect outline 9 x 20 r4.5 |
| Settings | three 22 x 2 bars with circle r3.2 knobs at different x |

Other glyphs: ghost (rrect r11 body + rect + three r3.67 circles for the hem + two 3.2 x 5.6 rrect eyes), switch tick (two lines, 1.8 px), chevron (two lines, 2 px), clear x, magnifier (circle outline r6 + 2.4 px line), status icons (7.6).

---

## 9. Motion

Easing names: `out-cubic` = 1-(1-t)^3, `in-cubic` = t^3, `linear`. Time is wall clock, not frame count. All animations are **skipped** (state changes instantly) when Settings > Motion is Reduced or Off, or when the paint budget is exceeded (section 12). Nothing flashes more than 3 times a second; there is no shake.

| Element | Trigger | Animation | Duration | Easing |
|---|---|---|---|---|
| Panel open | F4 | alpha 0 -> 1 (window `SourceConstantAlpha`), window slides from +16 px right to 0, wordmark slice offset +10 -> +3 px | 140 ms (slice 220 ms) | out-cubic |
| Panel close | F4 | alpha 1 -> 0, slides to +8 px, then hide window | 100 ms | in-cubic |
| Selection | Up/Down | new row's selected weight 0 -> 1; the row left starts at weight .30 and decays to 0 (the echo) | 80 ms in, 260 ms echo | out-cubic |
| Press | Enter down / up | plate-pressed in / out | 60 ms / 120 ms | out-cubic |
| Switch | Enter | knob slides, track colour cross-fades, tick fades in over the last 60 ms; row plate alpha +.14 then back | 120 ms (flash 160 ms) | out-cubic |
| Slider | Left/Right | value and thumb move **instantly** (no lag while repeating); halo fades in 80 ms, out 200 ms after release | 80 / 200 ms | out-cubic |
| Selector | Left/Right | value swaps instantly, arrow nudges 2 px | 90 ms | out-cubic |
| Segmented | Left/Right/Enter | active pill slides | 100 ms | out-cubic |
| Tab switch | Tab / LB / RB | plate and underline slide to the new cell; old list fades out, new list fades in with an 8 px slide in the direction of travel; focus goes to the tab's remembered row | 140 ms (list 70 out + 90 in) | out-cubic |
| Sub page push/pop | Enter on Submenu / Back | same as tab switch, horizontal | 120 ms | out-cubic |
| Search glow | any typed key | glow ring in, out 600 ms after the last key | 80 ms in, 200 ms out | out-cubic |
| Caret | always on searchable pages | solid 600 ms after each key, then 530 ms on / 530 off | n/a | step |
| Result list | each keystroke | **no animation** (instant refilter; avoids jitter while typing) | 0 | n/a |
| Empty state | no results | ghost and text fade in | 120 ms | out-cubic |
| Footer message in | message arrives | tint alpha .14 -> .26 -> .14, text rises 6 px and fades in | 140 ms in, 300 ms tint | out-cubic |
| **Footer error countdown** | error or warning | bottom bar drains full -> 0, repaint at >= 20 Hz | **10 000 ms** | linear |
| **Footer error fade-out** | last 500 ms of the 10 s | whole message fades 1 -> 0, then help text fades back in | 500 ms + 150 ms | in-cubic / out-cubic |
| Starting dot | while init stages run | alpha .45 <-> 1 | 1200 ms loop | sine |

---

## 10. Input and navigation

Focus rules: opening always focuses the last selected row of the last tab (first selectable row the first time); a tab switch focuses that tab's remembered row; nothing is ever left unfocused; group headers are skipped; Up on the first row wraps to the last (as today).

| Action | Keyboard | Pad | Note |
|---|---|---|---|
| Open / close | F4 | RB + d-pad Left | unchanged |
| Move | Up / Down (numpad 8 / 2) | d-pad Up / Down | unchanged, repeats |
| Adjust value, page a long list | Left / Right (numpad 4 / 6) | d-pad Left / Right | unchanged: pages +-10 on lists |
| Select / toggle / apply | Enter (numpad 5) | A | unchanged |
| Back (pop sub page; leave search) | Backspace (numpad 0) | B | unchanged |
| **Next / previous tab** | **Tab / Shift+Tab, numpad 9 / 7** | **RB / LB** | new |
| **Filter a searchable page** | letters, digits, Space, `-` (typed at once, v0.3.0) | n/a | live field, no mode |
| Erase / leave | Backspace erases a character; on an empty field it goes back | B | |

Pad tab switching: because `RB + Left` closes the menu, **RB fires on release, and only if Left was not pressed while RB was held** (otherwise closing would flip a tab first). If that is unwanted use LT / RT instead.

Typed keys already work and are withheld from the game only while a searchable page is open (`input::typable_key`, v0.3.0); no new plumbing is needed for the field. New input for the design: `Input::TabNext` / `TabPrev` (Tab, Shift+Tab, numpad 9 / 7, pad RB / LB); add those keys to `KEYS` so they are withheld from the game while the menu is open. While the field has text, Tab still switches tabs; the filter is cleared when leaving the page (v0.3.0), so it is cleared on tab switch too.

---

## 11. Page map and content

| Tab | Source today | Contents |
|---|---|---|
| Player | `PLAYER` | existing rows; the `Character` action row becomes a shortcut that switches to the Character tab |
| **Character** | `peds.rs` | search field + ped model list (hundreds, ASCII names). Section bar `shown of total`. Enter swaps the model; `Current` chip on the ped in use. On foot only (v0.3.0): when not possible the footer shows the error |
| Weapons | `WEAPONS_PAGE` (searchable) | search field; row `Give to` = segmented `On me` / `On floor` (Left/Right/Enter flip it; replaces the Settings > Weapons pickup toggle planned in v0.3.0, still persisted in `ghst-trainer.ini`; help line explains both); `Give loadout (F6)`; then group headers and weapons. `Carried` chip where known. `Give to` and the loadout row stay visible while filtering; group headers hide when a query is active |
| Vehicles | `SPAWN` + `VEHICLE` (searchable) | search field, group `Current vehicle` (Repair & clean, Flip upright, Boost, Invincible vehicle, Engine, More power), group `Spawn` (325 models). Hide the first group while a query is active |
| Boats | `BOATS_PAGE` (searchable) | search field + list |
| Aircraft | `AIRCRAFT_PAGE` (searchable) | search field + list |
| Teleport | `TELEPORT` + waypoint row from `WORLD` | Teleport to waypoint, Save position, Saved position, Forward 10 m |
| World | `WORLD` minus teleports | time presets, Freeze time, Weather and Time of day (sub pages, breadcrumb `World > Weather`), Slow motion, Clear area, skips, Inspect, spawns |
| Settings | `SETTINGS` | Menu size (existing), plus **new rows**: Menu side (`Right`/`Left`), Panel opacity (80-100%, default 90), Motion (`Full`/`Reduced`/`Off`), Hotkeys, About |

---

## 12. Implementation notes for Hal

**Primitives to add to `Canvas` (paint.rs), all straight-alpha-in, premultiplied-out like `blend`:**

| Primitive | How |
|---|---|
| `rrect_fill(x,y,w,h,r,colour)` | signed distance: `q = abs(p - centre) - (half_size - r)`; `d = length(max(q,0)) + min(max(q.x,q.y),0) - r`; `cover = clamp(0.5 - d, 0, 1)`. Only touch the bbox |
| `rrect_outline(..., t, colour)` | `cover = clamp(0.5 - (abs(d + t/2) - t/2), 0, 1)` |
| `circle` | `rrect` with `r = h/2` |
| `grad_v`, `grad_h` | per-row (per-column) lerp of two RGBA; combine with the rrect cover for rounded gradient plates. The old `banner()` can go |
| `tri(p0,p1,p2)` | existing `arrow` generalised: edge-function coverage |
| `line(a,b,t)` | distance to segment, `cover = clamp(0.5 - (dist - t/2), 0, 1)`; used by ticks, x, chevrons, magnifier handle |
| `text` additions | `shadow: bool` (second pass, offset (0,+1*s), `shadow` token), `clip_rows`, `x_offset`, `tracking` (extra advance per glyph) |

**Theme (`theme.rs`):** put the new tokens in `Theme` (section 3 and 4 values) and make `Theme::GHOST` the new `CURRENT`; paint reads only from it. Field mapping from v0.3.0: `banner_top/bottom` -> `head-top/bottom`; `bar`, `help_box` -> `ink-deep`; `row_dark` -> none (rows are transparent on the backing); `row_selected` -> `plate`; `accent` -> `ecto`; `caption` -> `mist`; `dim_on_dark`, `dim_on_selected` -> `fog`; `toggle_on` -> `ecto`; `warn` -> `sodium` (add `signal`, `stroke`, `raised`, `edge`, `track`, `off-track`, `knob`, `on-ecto`); `width` 432 -> 480, `header` 108 -> 64, `row` 36 -> 40, `left/top` 28 -> 40, `body_px` 20 -> 22, `title_px` -> 30 (display), `caption_px` 18 stays (label), add `help_px` 20. `arrows`, `subtitle`, `gap`, `line` go away. The key-repeat and `toggle_gap` fields do not change.

**Fonts (`font.rs`, `gdi.rs`, `Fonts`):** add `Face::Display` ("Segoe UI Black", `FW_BLACK`) and a 20 px help atlas; keep `Body` 22 (was 20) and `Bold` 18. Remove `Face::Script`.

**Draw order, per layer** (unselected layer, then selected layer; they differ only in the rows):
1. outer ring (`ring`), backing (`ink-top` -> `ink-bot`, radius 14)
2. header band, bottom line, ghost afterimage, ghost, wordmark (two clipped text draws), status chip
3. tab strip: current tab plate + underline, then icons
4. section bar
5. list: group headers, search field, then per row: plate (selected layer only) -> match chips -> label -> right widget
6. scrollbar
7. footer (tint, stripe, icon, text, countdown bar)
8. hint bar
9. panel outline (`edge`, 1 px) last, so nothing overhangs the rounded corners
Text always shadow first, then colour.

**Compose (`overlay.rs::compose`):** replace the single highlight band with per-row weights. `compose(layers, weights: &[f32])`: for each row band, `out = unselected * (1 - w) + selected * w` on the premultiplied pixels (rows with `w == 0` copy the unselected layer, `w == 1` the selected one). The echo is then just a weight vector in the animation state; the plates sit at identical positions in both layers, so there is no re-layout and no repaint. Keep `Layers.highlight` as the target row; add `weights`.

**Window-level animation:** open/close alpha with `UpdateLayeredWindow(..., SourceConstantAlpha = a)` and the slide by changing the `to` point. Closing now hides immediately (`knobs::set_work(DRAW,false)`); keep drawing for 100 ms for the fade, then hide.

**Repaint policy (`app.rs::run`):** idle 500 ms as today. While any animation is active (switch knob, tab slide, footer countdown/fade, starting dot) repaint at 60 Hz with an explicit animation clock passed to `paint`. Footer countdown needs >= 20 Hz only. If a paint takes more than 6 ms, set a session flag that drops to Reduced motion (4K at `s = 2` is the risk: the CPU painter touches ~1.3 M pixels per layer).

**Model / View changes (`model.rs`):**
- `View`: add `tabs: Vec<TabView{icon, enabled}>`, `tab: usize`, `footer: Status{kind: Help|Success|Warn|Error|Working, text}`; extend `search: Option<String>` to `Option<SearchView{query, total, shown}>`; keep the message's `Instant` outside `View`'s `PartialEq` (it drives the animation clock, not equality).
- `Row`: add `group_header: bool`, `chip: Option<&str>`, `match_ranges: Vec<(usize, usize)>`; `Right` gains `Slider{frac, ticks, text}`, `Segment{opts, index}`, keeps `Toggle`, `Value`, `Submenu`.
- `Menu`: a top-level `tab` over the root pages (replaces the Main menu list; sub pages still push on the stack). Filtering already lives in `Menu::filter` / `listed()`; keep it and add `shown`/`total` counts and match ranges to the view (only the visible rows are painted).
- `Input`: add `TabNext`, `TabPrev` (`Type(char)` exists).
- `knobs::take_notice()`: return a level instead of the `warns` bool: Error for a failed `set`, Warn for an unavailable reason, Success for `Ok(Some(line))`. Errors keep 10 s and are not cleared by cursor moves.
- Layout constants in `paint.rs`: `WIDTH 480`, `HEADER 64`, `TABS 52`, `SECTION 36`, `ROW 40`, `FOOTER 64`, `HINT 36`, `VISIBLE 11` (unchanged), `LEFT/TOP -> MARGIN 40`.

**Tests to adapt:** the pixel tests in `paint.rs` assume the purple palette, `rows_top = header + subtitle`, and 36 px rows. Rewrite them around the tokens above (e.g. selected plate centre pixel has `ecto` hue and alpha > 40; the footer error text pixel is `bone`).

**Mockup-to-code mapping:** `tools/ui_v0_3_mockup.py` is a one-to-one drawing of this spec using only the primitives listed above (`rrect`, `circle`, `tri`, `line`, `text` with shadow, vertical/horizontal gradient); read it for exact coordinates.

---

## 13. Accessibility

- Body and footer text >= 18 px at 1080p (22 / 20 / 18), scalable 0.6-1.6 with Menu size; below `s = 0.73` the body font stops shrinking.
- Contrast: all text >= 4.5:1 on the worst-case scene (table in 3); non-text controls >= 3:1.
- Colour is never the only signal: switch state = knob side + tick; disabled = info icon; error/warning/success = different icon shapes; search match = chip + underline; segmented active = fill + position.
- Keyboard and pad reach everything; every state has a visible focus (plate + bar); focus is never lost on tab change.
- Motion: Settings > Motion; no flashing above 3 Hz; no screen shake; results never animate while typing.
- Errors stay 10 s, so they can be read; the full text is in the log.
- Longer strings (German is about 30% longer): labels truncate with `...` at a fixed width and the footer wraps to 2 lines; nothing grows the panel.

---

## 14. Open questions for acedeeno

1. **Position:** top right is free of VIctory UI, but is it clear of the game's own HUD in GTA VI? Settings > Menu side is in the spec; confirm Right as the default.
2. **Tab keys on pad:** LB/RB (with the "RB fires on release unless Left was held" rule) or LT/RT?
3. **Controller search:** pads cannot type. Want a letter jump (for example Y = next first letter A..Z) on long lists? Not in this spec; it is a small add.
4. **WASD while a searchable page is open:** letters are withheld (v0.3.0), so you cannot walk with the menu on Character, Vehicles, Boats, Aircraft or Weapons. Fine, or want a hold-to-peek?
5. **Name:** wordmark says `GHST`; the repo and README say `GHST Trainer`. Keep the short mark in the header?
6. **Panel opacity default** .90 is a readability choice; the setting allows 80-100%.
7. **Ped names:** the real ped catalog (names and count) is needed before the Character page is final.
