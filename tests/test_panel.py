"""What must hold on the panel, measured in the real typeface and the real pixels."""

from itertools import combinations

import controls as c
import numpy as np
import panel
import pytest


def label_boxes():
    boxes = {}
    for control in c.CONTROLS:
        if control.label:
            x, y = panel.label_place(control)
            boxes[f"label of {control.name}"] = text_box(control.label, panel.MAIN if control.look == "main" else panel.LABEL, x, y)
    for text, x, y in c.TITLES:
        boxes[f"title {text}"] = text_box(text, panel.TITLE, x, y, "routed-gothic-wide")
    for text, x, y in panel.cutoff_marks():
        boxes[f"mark {text}"] = text_box(text, panel.NUMBER, x, y)
    for control in c.CONTROLS:
        place = panel.ring_place(control)
        if place:
            boxes[f"ring of {control.name}"] = [place[0] - panel.RING, place[1] - panel.RING, place[0] + panel.RING, place[1] + panel.RING]
    boxes["version"] = text_box(c.VERSION, panel.NUMBER, *panel.VERSION_PLACE)
    text, x, y, size = panel.WORDMARK
    boxes["wordmark"] = text_box(text, size, x, y, "routed-gothic-wide")
    return boxes


def text_box(text, size, x, y, face="routed-gothic"):
    box = panel.font(size, face).getbbox(text, anchor="mm")
    return [x + box[0] / 2, y + box[1] / 2, x + box[2] / 2, y + box[3] / 2]


def control_boxes():
    return {k.name: [k.x, k.y, k.x + k.w, k.y + k.h] for k in c.CONTROLS} | {
        "scope": [c.SCOPE[0], c.SCOPE[1], c.SCOPE[0] + c.SCOPE[2], c.SCOPE[1] + c.SCOPE[3]]
    } | {f"cell {c.PADS[n].name}": [x, y, x + c.CELL_W, y + c.CELL_H] for n, x, y in c.cells()}


def overlap(a, b, gap=0):
    return a[0] < b[2] + gap and b[0] < a[2] + gap and a[1] < b[3] + gap and b[1] < a[3] + gap


def test_nothing_overlaps():
    boxes = control_boxes() | label_boxes()
    # The numbers sit in the corners of the round cutoff knob's square box.
    boxes = {name: box for name, box in boxes.items() if not name.startswith("mark")}
    clashes = [(m, n) for (m, a), (n, b) in combinations(boxes.items(), 2) if overlap(a, b)]
    assert clashes == []


def test_labels_do_not_run_together():
    boxes = {name: box for name, box in label_boxes().items() if not name.startswith("ring")}
    clashes = [(m, n) for (m, a), (n, b) in combinations(boxes.items(), 2) if overlap(a, b, gap=4)]
    assert clashes == []


def test_every_knob_of_the_device_has_its_ring():
    numbers = sorted(c.knob_number(k.tag) for k in c.CONTROLS if panel.ring_place(k))
    assert numbers == list(range(1, 9))


def test_a_name_and_its_bar_fit_into_the_cell():
    for number, x, y in c.cells():
        name = text_box(c.PADS[number].name, panel.CELL_LABEL, x + c.CELL_W / 2, y + 11)
        left, top, width, height = c.cell_bar(x, y)
        assert x < name[0] and name[2] < x + c.CELL_W and y < name[1] and name[3] < top
        assert x < left and left + width < x + c.CELL_W and top + height < y + c.CELL_H


def test_cutoff_numbers_clear_the_knob():
    knob = c.BY_TAG["cutoff"]
    x, y = knob.centre
    for text, mx, my in panel.cutoff_marks():
        x1, y1, x2, y2 = text_box(text, panel.NUMBER, mx, my)
        nearest = np.hypot(min(max(x, x1), x2) - x, min(max(y, y1), y2) - y)
        assert nearest > knob.w / 2, text


def test_controls_stay_clear_of_the_keyboard():
    for name, box in control_boxes().items():
        assert box[3] <= c.FLOOR and box[0] >= 0 and box[2] <= c.WIDTH, name


def luminance(pixels):
    channel = np.asarray(pixels, float) / 255
    channel = np.where(channel <= 0.03928, channel / 12.92, ((channel + 0.055) / 1.055) ** 2.4)
    return channel @ [0.2126, 0.7152, 0.0722]


def test_lettering_contrast_is_at_least_aa():
    ground = luminance(panel.encode(panel.ground()))
    ivory = luminance(panel.IVORY)
    for name, box in label_boxes().items():
        x1, y1, x2, y2 = (round(v * panel.SCALE) for v in box)
        brightest = ground[max(y1, 0) : y2, x1:x2].max()
        assert (ivory + 0.05) / (brightest + 0.05) >= 4.5, name


def test_red_marks_modulation_depth_and_nothing_else():
    red = {control.name for control in c.CONTROLS if control.look == "depth"}
    assert red == {"Envelope to cutoff", "Envelope to shape", "Velocity depth", "LFO to pitch", "LFO to cutoff", "LFO to shape", "Wobble"}


@pytest.mark.parametrize("name", ["Osc 1 tune", "Reverb mix", "Glide time"])
def test_shadows_fall_away_from_the_lamp(name):
    control = next(k for k in c.CONTROLS if k.name == name)
    x, y = control.centre
    dx, dy = panel.shadow_offset(x, y)
    away_x, away_y = x - panel.LAMP[0], y - panel.LAMP[1]
    assert away_x * dy - away_y * dx == pytest.approx(0, abs=1e-6)  # parallel
    assert away_x * dx + away_y * dy > 0  # and pointing away
