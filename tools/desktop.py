#!/usr/bin/env python3
"""Build Phase's MPC desktop layouts and their assets from the native parameter map."""

import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(os.environ["MPC_SDK"]) / "tools"))
from gui_builder import Layout
import presets as sdk

from gen_ui_assets import DESKTOP_FADER_H, FADER_W

PROJECT = Path(__file__).resolve().parents[1] / "plugins/phase"
PAGES = {
    "Voice & Envelopes": (
        ("Line 1", (1, 2, 3, 4)),
        ("Timbre & Output", (5, 15, 14, 0)),
        ("DCW Envelope", (6, 7, 8, 13)),
        ("DCA Envelope", (9, 10, 11, 12)),
    ),
    "Layer & Modulation": (
        ("Line 2", (16, 17, 18, 19)),
        ("Voice & Pitch", (28, 20, 24, 25)),
        ("Line 2 Mix", (21, 22, 23, 29)),
        ("Vibrato & Space", (26, 27, 30, 31)),
    ),
}
PROGRAM = (
    ("Oscillator", (1, 2, 3, 4)),
    ("Timbre", (5, 15, 14)),
    ("Amplitude Envelope", (9, 10, 11, 12)),
    ("Mix", (21, 30, 0)),
)
BIPOLAR = {19, 20, 23}
ACCENT = "ff70c296"
CELL = 234
INSET = 16
GUTTER = 16


def section(layout, title, params, x, y, height, faders):
    width = len(params) * CELL + 2 * INSET
    content = layout.text(title, INSET, 6, width - 2 * INSET, 44, layout.TEXT, layout.heading, "SemiBold")
    content += layout.rect(INSET, 48, width - 2 * INSET, 2, layout.rule_colour)
    for column, param in enumerate(params):
        left = INSET + column * CELL
        cell_width = CELL - 8
        if layout.params[param]["choices"]:
            content += layout.combo_cell(param, left, 60, w=cell_width)
        elif faders:
            content += layout.fader_cell(param, left, 60, w=cell_width)
        else:
            kind = "knob_bi" if param in BIPOLAR else "knob_uni"
            content += layout.knob_cell(param, left, 60, kind, w=cell_width)
    return layout.group(content, x, y, width, height, name=title, colour=layout.panel_colour)


def draw(panel, registry):
    layout = Layout(str(PROJECT / "build/params.json"),
                    accent=ACCENT, text="ffe0eee8", dim="ffb4c0ba",
                    background="ff121317", panel="ff24212e", rule="ff5a3e7a",
                    kit={"theme": "violet", "accent": ACCENT})
    # VST's generic dump guesses the kind from display strings. Use the
    # registered types so numeric octave choices and bipolar tuning stay distinct.
    for dump, param in zip(layout.params, registry["params"], strict=True):
        dump.update({key: param[key] for key in ("kind", "choices", "min", "max")})
    if not panel:
        layout.add_strip("fader_v_uni", "desktop_fader.png", FADER_W, DESKTOP_FADER_H, frames=65)
    margin = 28
    left_width = 4 * CELL + 2 * INSET
    right_width = (3 if panel else 4) * CELL + 2 * INSET
    width = 2 * margin + left_width + right_width + GUTTER
    root = layout.text("PHASE", margin, 14, 230, 64, layout.TITLE, layout.accent, "Bold")
    height = 718 if panel else 782
    if not panel:
        root += layout.tabs("page", list(PAGES), 272, 18, w=316)
    root += layout.rect(margin, 81, width - 2 * margin, 3, layout.rule_colour)

    pages = {"Program Edit": PROGRAM} if panel else PAGES
    for index, (page, sections) in enumerate(pages.items()):
        content = []
        for cell, (title, params) in enumerate(sections):
            row, column = divmod(cell, 2)
            x = column * (left_width + GUTTER)
            faders = not panel and title.endswith("Envelope")
            content += section(layout, title, params, x, row * 312, 366 if faders else 296, faders)
        root += layout.group(content, margin, 96, width - 2 * margin, height - 96,
                             when=None if panel else layout.on_tab("page", index), name=page)
    skin = "GUI-ProgramEdit.json" if panel else "GUI-Popout.json"
    layout.save(str(PROJECT / "skins" / skin), "Phase", root, width, height)


if __name__ == "__main__":
    registry = sdk.describe(str(PROJECT), sdk.load_manifest(PROJECT))
    draw(False, registry)
    draw(True, registry)
