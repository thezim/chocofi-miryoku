# Chocofi Miryoku — Vial conversion

Vial version of the ZMK keymap from
[`sgomezsal/miryoku-chocofi-layout`](https://github.com/sgomezsal/miryoku-chocofi-layout)
(`config/corne.keymap`), built to match the existing Chocofi Vial firmware and
`Chocofi/chocofi-thezim-layout.vil`.

| File | Purpose |
| --- | --- |
| `chocofi-miryoku.vil` | Vial keymap file (10 layers in the 8×6 Chocofi/RP2040 Vial matrix). Load it in Vial's Keymap editor. |
| `generate_vial.py` | Script that builds the `.vil` from the layer tables and the existing-layout template (edit + re-run to tweak). |

## Matched to your current Chocofi setup

Your current `.vil` and the `vial.json` embedded in the RP2040 UF2s in
`Chocofi/firmware/original/` agree with the assumed Corne-style matrix:

- name `Chocofi`, 8 rows × 6 cols, Vial UID `0xd1ed568029a06b3b` (same as stock crkbd)
- left half rows 0–2, cols 1–5; right half rows 4–6, cols 1–5
- thumbs `[3,3] [3,4] [3,5]` and `[7,5] [7,4] [7,3]`
- 36 keys; col 0 and 4 other cells are `-1`

So the file is built as follows:

- **10 layers** total: layers 0–7 are Miryoku; layers 8–9 are filled with `KC_TRNS`
  to preserve your firmware's layer count (Miryoku only uses 8 layers).
- **Existing dynamic entries are preserved verbatim** from
  `chocofi-thezim-layout.vil`: 16 macros (including your M0/M1 text macros),
  32 tap dances, 32 key overrides, combos, alt-repeat and settings. This matters
  because loading a `.vil` replaces all firmware macros; an empty macro list would
  wipe them. The Miryoku layers do not bind `M0`/`M1`/`TD(...)`, so those entries
  remain available in Vial but unused.
- **Same UID**, so Vial should load it without the "different keyboard" prompt.

## Layer mapping

| Layer | ZMK name | Held via (thumb) |
| --- | --- | --- |
| 0 | Base (Colemak-DH) | — |
| 1 | Nav | `LT1(KC_SPACE)` |
| 2 | Mouse | `LT2(KC_TAB)` |
| 3 | Button | `LT3(KC_Z)` / `LT3(KC_SLASH)` |
| 4 | Media | `LT4(KC_ESCAPE)` |
| 5 | Num | `LT5(KC_BSPACE)` |
| 6 | Sym | `LT6(KC_ENTER)` |
| 7 | Fun | `LT7(KC_DELETE)` |

Home-row mods: `LGUI_T(KC_A)`, `LALT_T(KC_R)`, `LCTL_T(KC_S)`, `LSFT_T(KC_T)` /
`RSFT_T(KC_N)`, `RCTL_T(KC_E)`, `LALT_T(KC_I)`, `LGUI_T(KC_O)`.
`&none` was kept as `KC_NO` (blocking), not `KC_TRNS`, so higher layers behave like the
ZMK original. The ZMK `combos { }` block is empty, so there are no combos to port.

## Using it

1. Open Vial with the Chocofi connected, go to the **Keymap** editor,
   **File → Load saved layout...**, and choose `chocofi-miryoku.vil`.
2. The file should load directly (matching UID). If Vial asks
   *"Saved keymap belongs to a different keyboard"*, choose **Yes**.

## Firmware status and what still needs a rebuild

Your current UF2s are already wired Vial firmware for an RP2040 controller
(`Chocofi`, 10 layers), so the 8-layer keymap with layer-taps and home-row mods
should load as-is. However, their USB HID report descriptors only expose keyboard
reports plus the Vial raw-HID interface — there is **no mouse or consumer/media
HID collection**. The **Mouse** layer (`KC_MS_*`, `KC_WH_*`, `KC_BTN*`) and the
**Media** layer (`KC_MPLY`, `KC_VOLU`, ...) will store in Vial but will not
produce mouse or media-key output on the current firmware until it is rebuilt.

When rebuilding from your Chocofi Vial source, add/enable:

```make
# rules.mk
MOUSEKEY_ENABLE = yes   # Mouse layer (KC_MS_*, KC_WH_*, KC_BTN*)
EXTRAKEY_ENABLE = yes   # Media layer (KC_MPLY, KC_VOLU, ...)
```

Keep the existing dynamic-feature counts (`DYNAMIC_KEYMAP_LAYER_COUNT 10`,
16 macros, 32 tap dances, 32 key overrides) so your preserved entries keep
working. Optional tapping feel to approximate the ZMK `balanced` hold behaviour:

```c
// config.h
#define TAPPING_TERM 165
#define PERMISSIVE_HOLD
#define QUICK_TAP_TERM 0
```

Vial's `settings` object in the file is `{}` (same as your current layout), so
none of the firmware's QMK settings are overwritten on load.

## Differences from the ZMK original

Keys that have no wired-QMK/Vial equivalent were set to `KC_NO`:

| ZMK key | Where | Vial |
| --- | --- | --- |
| `&ext_power EP_TOG` | Media, left `[1,3]` | `KC_NO` (battery/peripheral power control) |
| `&out OUT_TOG` | Media, right `[2,1]` | `KC_NO` (ZMK output selection) |
| `&bt BT_SEL 0..3` | Media, right `[2,2]`–`[2,5]` | `KC_NO` (Bluetooth profiles) |

Behavioural approximations:

- `C_AC_UNDO/CUT/COPY/PASTE/REDO` (consumer-page actions) → `KC_UNDO/KC_CUT/KC_COPY/KC_PSTE/KC_AGIN`
  (keyboard-page equivalents; same effect on macOS/Windows, most apps on Linux).
- `C_MENU` → `KC_APPLICATION`, `SYSREQ` → `KC_PSCREEN`, `PAUSE_BREAK` → `KC_PAUSE`.
- ZMK's `hold-trigger-key-positions` (home-row mods only trigger on the opposite hand) has
  no direct QMK equivalent; `PERMISSIVE_HOLD` gives the closest feel.
