#!/usr/bin/env python3
"""
Generate a Vial (.vil) keymap for the 36-key Chocofi from the ZMK keymap at
https://github.com/sgomezsal/miryoku-chocofi-layout (config/corne.keymap).

Matrix assumptions
------------------
Chocofi is wired like the Corne/crkbd (the ZMK repo builds the stock
`corne_left` / `corne_right` shields for it):
  * 8 rows x 6 cols matrix, rows 0-3 = left half, rows 4-7 = right half
  * left half  uses cols 1..5 (col 0 unused)
  * right half uses cols 1..5 (col 0 unused)
  * left thumbs  = row 3, cols 3,4,5 ; right thumbs = row 7, cols 5,4,3
    which is exactly QMK's `LAYOUT_split_3x5_3` for crkbd.

ZMK keymap order (12 keys per row + 6 thumbs) maps to the matrix as:
  * row r (0..2), slots 0..5   -> matrix [r][slot]
  * row r (0..2), slots 6..11  -> matrix [r+4][11-slot]   (right half reversed)
  * thumbs 36..38              -> [3][3] [3][4] [3][5]
  * thumbs 39..41              -> [7][5] [7][4] [7][3]
Slots 0 and 11 of each alpha row are the missing outer column (ZMK &none).
"""

import argparse
import copy
import json
from pathlib import Path

NO = None  # ZMK &none  ->  Vial KC_NO

# ZMK layer index -> name (order of layers in config/corne.keymap)
LAYER_NAMES = ["Base", "Nav", "Mouse", "Button", "Media", "Num", "Sym", "Fun"]

# Each layer: 42 entries in ZMK keymap order (12 + 12 + 12 + 6).
# Values are Vial/QMK keycode strings; NO means KC_NO.
LAYERS = {
    "Base": [
        NO, "KC_Q", "KC_W", "KC_F", "KC_P", "KC_B",
        "KC_J", "KC_L", "KC_U", "KC_Y", "KC_QUOTE", NO,
        NO, "LGUI_T(KC_A)", "LALT_T(KC_R)", "LCTL_T(KC_S)", "LSFT_T(KC_T)", "KC_G",
        "KC_M", "RSFT_T(KC_N)", "RCTL_T(KC_E)", "LALT_T(KC_I)", "LGUI_T(KC_O)", NO,
        NO, "LT3(KC_Z)", "KC_X", "KC_C", "KC_D", "KC_V",
        "KC_K", "KC_H", "KC_COMMA", "KC_DOT", "LT3(KC_SLASH)", NO,
        "LT4(KC_ESCAPE)", "LT1(KC_SPACE)", "LT2(KC_TAB)",
        "LT6(KC_ENTER)", "LT5(KC_BSPACE)", "LT7(KC_DELETE)",
    ],
    "Nav": [
        NO, NO, NO, NO, NO, NO,
        "KC_AGIN", "KC_PSTE", "KC_COPY", "KC_CUT", "KC_UNDO", NO,
        NO, "KC_LGUI", "KC_LALT", "KC_LCTL", "KC_LSFT", NO,
        "KC_CAPSLOCK", "KC_LEFT", "KC_DOWN", "KC_UP", "KC_RIGHT", NO,
        NO, NO, NO, NO, NO, NO,
        "KC_INSERT", "KC_HOME", "KC_PGDOWN", "KC_PGUP", "KC_END", NO,
        NO, NO, NO,
        "KC_ENTER", "KC_BSPACE", "KC_DELETE",
    ],
    "Mouse": [
        NO, NO, NO, NO, NO, NO,
        "KC_AGIN", "KC_PSTE", "KC_COPY", "KC_CUT", "KC_UNDO", NO,
        NO, "KC_LGUI", "KC_LALT", "KC_LCTL", "KC_LSFT", NO,
        NO, "KC_MS_L", "KC_MS_D", "KC_MS_U", "KC_MS_R", NO,
        NO, NO, NO, NO, NO, NO,
        NO, "KC_WH_L", "KC_WH_D", "KC_WH_U", "KC_WH_R", NO,
        NO, NO, NO,
        "KC_BTN2", "KC_BTN1", "KC_BTN3",
    ],
    "Button": [
        NO, "KC_UNDO", "KC_CUT", "KC_COPY", "KC_PSTE", "KC_AGIN",
        "KC_AGIN", "KC_PSTE", "KC_COPY", "KC_CUT", "KC_UNDO", NO,
        NO, "KC_LGUI", "KC_LALT", "KC_LCTL", "KC_LSFT", NO,
        NO, "KC_LSFT", "KC_RCTL", "KC_RALT", "KC_LGUI", NO,
        NO, "KC_UNDO", "KC_CUT", "KC_COPY", "KC_PSTE", "KC_AGIN",
        "KC_AGIN", "KC_PSTE", "KC_COPY", "KC_CUT", "KC_UNDO", NO,
        "KC_BTN3", "KC_BTN1", "KC_BTN2",
        "KC_BTN2", "KC_BTN1", "KC_BTN3",
    ],
    "Media": [
        NO, NO, NO, NO, NO, NO,
        NO, NO, NO, NO, NO, NO,
        NO, "KC_LGUI", "KC_LALT", "KC_LCTL", "KC_LSFT", NO,
        NO, "KC_MPRV", "KC_VOLD", "KC_VOLU", "KC_MNXT", NO,
        NO, NO, NO, NO, NO, NO,
        NO, NO, NO, NO, NO, NO,
        NO, NO, NO,
        "KC_MPLY", "KC_MNXT", "KC_MUTE",
    ],
    "Num": [
        NO, "KC_LBRACKET", "KC_7", "KC_8", "KC_9", "KC_RBRACKET",
        NO, NO, NO, NO, NO, NO,
        NO, "KC_SCOLON", "KC_4", "KC_5", "KC_6", "KC_EQUAL",
        NO, "KC_RSFT", "KC_RCTL", "KC_RALT", "KC_LGUI", NO,
        NO, "KC_GRAVE", "KC_1", "KC_2", "KC_3", "KC_BSLASH",
        NO, NO, NO, NO, NO, NO,
        "KC_DOT", "KC_0", "KC_MINUS",
        NO, NO, NO,
    ],
    "Sym": [
        NO, "KC_LCBR", "KC_AMPR", "KC_KP_ASTERISK", "KC_LPRN", "KC_RCBR",
        NO, NO, NO, NO, NO, NO,
        NO, "KC_COLN", "KC_DLR", "KC_PERC", "KC_CIRC", "KC_PLUS",
        NO, "KC_RSFT", "KC_RCTL", "KC_RALT", "KC_LGUI", NO,
        NO, "KC_TILD", "KC_EXLM", "KC_AT", "KC_HASH", "KC_PIPE",
        NO, NO, NO, NO, NO, NO,
        "KC_LPRN", "KC_RPRN", "KC_UNDS",
        NO, NO, NO,
    ],
    "Fun": [
        NO, "KC_F12", "KC_F7", "KC_F8", "KC_F9", "KC_PSCREEN",
        NO, NO, NO, NO, NO, NO,
        NO, "KC_F11", "KC_F4", "KC_F5", "KC_F6", "KC_SCROLLLOCK",
        NO, "KC_RSFT", "KC_RCTL", "KC_RALT", "KC_LGUI", NO,
        NO, "KC_F10", "KC_F1", "KC_F2", "KC_F3", "KC_PAUSE",
        NO, NO, NO, NO, NO, NO,
        "KC_APPLICATION", "KC_SPACE", "KC_TAB",
        NO, NO, NO,
    ],
}

ROWS, COLS = 8, 6

# crkbd (Corne) Vial keyboard UID from vial-qmk keyboards/crkbd/keymaps/vial/config.h:
# VIAL_KEYBOARD_UID {0x3B, 0x6B, 0xA0, 0x29, 0x80, 0x56, 0xED, 0xD1}
# Vial reads those 8 bytes as a little-endian uint64.
UID = int.from_bytes(bytes([0x3B, 0x6B, 0xA0, 0x29, 0x80, 0x56, 0xED, 0xD1]), "little")


def zmk_pos_to_matrix(p: int):
    """Map a ZMK keymap slot index (0..41) to (row, col) in the 8x6 matrix."""
    if 36 <= p <= 41:
        thumbs = [(3, 3), (3, 4), (3, 5), (7, 5), (7, 4), (7, 3)]
        return thumbs[p - 36]
    r, k = divmod(p, 12)
    if k <= 5:
        return (r, k)
    return (r + 4, 11 - k)


def build_matrix_layer(slots):
    assert len(slots) == 42, len(slots)
    matrix = [[-1 for _ in range(COLS)] for _ in range(ROWS)]
    for p, kc in enumerate(slots):
        r, c = zmk_pos_to_matrix(p)
        matrix[r][c] = kc if kc is not None else "KC_NO"
    return matrix


#: The user's current Chocofi Vial layout, used as the template for firmware
#: metadata (UID, layer count, macros, tap dances, key overrides). Loading a
#: .vil replaces the firmware's macros, so the template's macro array is
#: carried over verbatim instead of being left empty.
DEFAULT_TEMPLATE = Path("/Users/greg/Documents/Chocofi/chocofi-thezim-layout.vil")


def build_empty_layer(fill="KC_TRNS"):
    """A layer with the 36 Chocofi keys set to `fill` (and -1 elsewhere)."""
    matrix = [[-1 for _ in range(COLS)] for _ in range(ROWS)]
    for p in range(42):
        r, c = zmk_pos_to_matrix(p)
        matrix[r][c] = fill
    return matrix


def build_vil(template=None):
    layout = [build_matrix_layer(LAYERS[name]) for name in LAYER_NAMES]

    if template is not None:
        # Match the layer count of the keyboard we are loading into. Miryoku
        # only defines 8 layers; any extra layers get a harmless KC_TRNS fill.
        total_layers = max(len(layout), len(template["layout"]))
        while len(layout) < total_layers:
            layout.append(build_empty_layer("KC_TRNS"))
        # Keep the template's encoder layout shape (empty lists on Chocofi),
        # and carry dynamic entries over unchanged so loading does not clear
        # macros / tap dances / key overrides already on the keyboard.
        encoders = copy.deepcopy(template.get("encoder_layout", []))
        while len(encoders) < total_layers:
            encoders.append([])
        encoders = encoders[:total_layers]
        metadata = {
            "uid": template.get("uid", UID),
            "vial_protocol": template.get("vial_protocol", 6),
            "via_protocol": template.get("via_protocol", 9),
            "layout_options": template.get("layout_options", -1),
            "macro": copy.deepcopy(template.get("macro", [])),
            "tap_dance": copy.deepcopy(template.get("tap_dance", [])),
            "combo": copy.deepcopy(template.get("combo", [])),
            "key_override": copy.deepcopy(template.get("key_override", [])),
            "alt_repeat_key": copy.deepcopy(template.get("alt_repeat_key", [])),
            "settings": copy.deepcopy(template.get("settings", {})),
        }
    else:
        total_layers = len(layout)
        encoders = [[] for _ in range(total_layers)]
        metadata = {
            "uid": UID,
            "vial_protocol": 6,
            "via_protocol": 9,
            "layout_options": -1,
            "macro": [],
            "tap_dance": [],
            "combo": [],
            "key_override": [],
            "alt_repeat_key": [],
            "settings": {},
        }

    return {
        "version": 1,
        "uid": metadata["uid"],
        "layout": layout,
        "encoder_layout": encoders,
        "layout_options": metadata["layout_options"],
        "macro": metadata["macro"],
        "vial_protocol": metadata["vial_protocol"],
        "via_protocol": metadata["via_protocol"],
        "tap_dance": metadata["tap_dance"],
        "combo": metadata["combo"],
        "key_override": metadata["key_override"],
        "alt_repeat_key": metadata["alt_repeat_key"],
        "settings": metadata["settings"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", nargs="?", default=str(Path(__file__).with_name("chocofi-miryoku.vil")),
                        help="output .vil path")
    parser.add_argument("--template", type=Path, default=None,
                        help="existing .vil to take UID, layer count and dynamic entries from "
                             f"(default: {DEFAULT_TEMPLATE} if it exists)")
    args = parser.parse_args()

    template_path = args.template
    if template_path is None and DEFAULT_TEMPLATE.exists():
        template_path = DEFAULT_TEMPLATE

    template = None
    if template_path is not None:
        template = json.loads(template_path.read_text())

    out = Path(args.out)
    vil = build_vil(template)
    out.write_text(json.dumps(vil, indent=2) + "\n")
    src = f" (template: {template_path})" if template_path is not None else ""
    print(f"wrote {out} ({len(vil['layout'])} layers, "
          f"{len(vil['macro'])} macros, {len(vil['tap_dance'])} tap dances, "
          f"{len(vil['key_override'])} key overrides){src}")


if __name__ == "__main__":
    main()
