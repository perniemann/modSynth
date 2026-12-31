"""What the knobs, the wheel and the pads do, read from the committed presets."""

import xml.etree.ElementTree as ET

import controls as c
import pytest
import validate
from conftest import ROOT
from patches import PATCHES

LIBRARY = ROOT / "modSynth"
ROOTS = {path.stem: ET.parse(path).getroot() for path in sorted(LIBRARY.glob("*.dspreset"))}
PADS = range(16, 24)
WITHOUT = {p["name"]: p["without"] for p in PATCHES}


def controllers(root):
    return {int(cc.get("number")): cc.findall("binding") for cc in root.findall("midi/cc")}


def sends(binding, value):
    """What a binding sends for a controller value of 0 to 127."""
    x = value / 127
    if binding.get("translation") == "linear":
        low, high = (float(binding.get(f"translationOutput{end}")) for end in ("Min", "Max"))
        return low + (high - low) * x
    points = [tuple(map(float, pair.split(","))) for pair in binding.get("translationTable").split(";")]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return points[-1][1]


def neutral(modulator):
    """What a modulator of depth 0 leaves its targets at: an LFO rests in the middle of its range, an envelope at the low end."""
    for binding in modulator:
        low, high = (float(binding.get(f"translationOutput{end}")) for end in ("Min", "Max"))
        rest = (low + high) / 2 if modulator.tag == "lfo" else low
        yield rest == pytest.approx({"add": 0, "multiply": 1}[binding.get("modBehavior")])


def test_every_preset_answers_alike():
    assert len(ROOTS) == 9
    whole = {number: ET.tostring(cc) for number, cc in zip(controllers(ROOTS["modSynth 2"]), ROOTS["modSynth 2"].findall("midi/cc"))}
    for name, root in ROOTS.items():
        found = {number: ET.tostring(cc).strip() for number, cc in zip(controllers(root), root.findall("midi/cc"))}
        assert set(whole) - set(found) == set(WITHOUT[name])
        assert all(text == whole[number].strip() for number, text in found.items())


def test_a_pad_left_out_has_a_blank_cell():
    for name, root in ROOTS.items():
        covers = {(int(r.get("x")), int(r.get("y"))) for r in root.findall("ui/tab/rectangle") if r.get("width") != "0"}
        assert covers == {(x, y) for number, x, y in c.cells() if number in WITHOUT[name]}


def test_the_knobs_of_the_device_are_the_decided_ones():
    names = ["cutoff", "resonance", "env-cutoff", "wobble", "amp-attack", "amp-release", "drive", "reverb-mix"]
    assert [c.MIDI[number] for number in c.KNOBS] == names


def test_the_pads_are_the_decided_ones():
    names = ["Osc 1 up", "Wobble", "Osc 2+3", "Osc 3 in", "Cutoff", "Reso", "Growl", "Noise"]
    assert [c.PADS[number].name for number in PADS] == names
    assert c.PAD_ROWS == (tuple(range(20, 24)), tuple(range(16, 20)))


def test_every_number_is_wired_once():
    numbers = [1, *c.MIDI, *c.PADS]
    assert len(set(numbers)) == len(numbers)
    found = [int(cc.get("number")) for cc in ROOTS["modSynth 2"].findall("midi/cc")]
    assert sorted(found) == sorted(numbers)


@pytest.mark.parametrize("name", ROOTS)
def test_a_released_pad_leaves_nothing_behind(name):
    root = ROOTS[name]
    modulators = list(root.find("modulators"))
    panel = [validate.target(b) for b in root.find("ui").iter("binding")]
    for number in sorted(set(PADS) - set(WITHOUT[name])):
        *moves, bar = controllers(root)[number]
        assert bar.get("parameter") == "WIDTH" and sends(bar, 0) == 0
        for move in moves:
            assert move.get("type") != "control"  # it would drag the panel along
            assert validate.target(move) not in panel  # nothing but the pad moves it
            assert sends(move, 0) == 0
            if move.get("parameter") == "MOD_AMOUNT":
                modulator = modulators[int(move.get("modulatorIndex"))]
                assert float(modulator.get("modAmount")) == 0
                assert all(neutral(modulator))


def test_the_lightest_touch_counts_and_harder_is_more():
    for number in PADS:
        for binding in controllers(ROOTS["modSynth 2"])[number]:
            steps = [sends(binding, value) for value in range(128)]
            assert steps[1] > 0 and all(b > a for a, b in zip(steps, steps[1:]))


@pytest.mark.parametrize("name", ROOTS)
def test_the_reso_pad_leaves_room_for_the_knob(name):
    if name == "Glass Whistle":
        return  # nearly a pure sine: there the pad alone goes to the end
    root = ROOTS[name]
    resonance = [b for b in root.find("ui").iter("binding") if b.get("parameter") == "FX_FILTER_RESONANCE"]
    push = [b for b in root.find("modulators").iter("binding") if b.get("parameter") == "FX_FILTER_RESONANCE"]
    assert max(float(b.get("translationOutputMax")) for b in resonance) + max(float(b.get("translationOutputMax")) for b in push) <= 5


def test_tooltips_name_the_knob():
    shown = {node.get("tags"): node.get("tooltip", "") for node in ROOTS["modSynth 2"].find("ui/tab")}
    for number in c.KNOBS:
        assert f"MPK mini: knob {number - 69}" in shown[c.MIDI[number]]


def test_the_readme_says_what_the_presets_do():
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    for number in c.KNOBS:
        assert f"| {number - 69} | {c.BY_TAG[c.MIDI[number]].name} |" in text
    for number, pad in c.PADS.items():
        assert f"| {pad.name} | {pad.does} | {number} |" in text
