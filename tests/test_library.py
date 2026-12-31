"""The committed library, and proof that the validator catches v1's mistakes."""

import shutil

import instrument
import pytest
import validate
from conftest import ROOT
from patches import PATCHES

LIBRARY = ROOT / "modSynth"
INIT = "modSynth 2.dspreset"


def test_library_is_clean():
    assert validate.check_library(LIBRARY) == []


def test_every_patch_is_shipped_and_listed():
    names = {p["name"] for p in PATCHES}
    assert {p.stem for p in LIBRARY.glob("*.dspreset")} == names
    listed = {n.get("file").removesuffix(".dspreset") for n in instrument.library().iter("preset")}
    assert listed == names - {"modSynth 2"}


def test_patches_name_real_controls():
    known = {control.tag for control in instrument.c.CONTROLS}
    for patch in PATCHES:
        assert set(patch["values"]) == known, patch["name"]


def test_no_group_stores_a_volume_of_its_own():
    # The player multiplies what a level knob sends by it: at 0 the oscillator would be silent for good.
    for patch in PATCHES:
        assert all(group.get("volume") is None for group in instrument.preset(patch).findall("groups/group"))


@pytest.mark.parametrize("old, new, complaint", [
    ('type="wave_shaper"', 'type="waveshaper"', "unknown effect type"),  # v1's dead Drive knob
    ('type="lowpass"', 'type="lowpass" loopCrossfadeLength="4"', "has no attribute"),
    ('parameter="FX_DRIVE"', 'parameter="FX_DRVE"', "unknown effect parameter"),
    ('path="Images/panel.png"', 'path="images/panel.png"', "case-sensitive"),
    ('waveform="noise"', 'waveforms="noise"', "has no attribute"),
    ('groupIndex="4" parameter="AMP_VOLUME"', 'groupIndex="0" parameter="AMP_VOLUME"', "fight over"),  # v1's Detune
    ('groupIndex="4" parameter="AMP_VOLUME"', 'groupIndex="9" parameter="AMP_VOLUME"', "points at nothing"),
    ('translationValue="triangle"', 'translationValue="tri"', "is not one of"),
    ('<group name="Osc 1"', '<group name="Osc 1" attack="1"', "cuts it off"),
    ('minVersion="1.43.0"', 'minVersion="1.20.0"', "needs player"),
    ("<oscillator />", '<oscillator waveform="saw" />', "overrides the panel"),
    ("</DecentSampler>", "", "not valid XML"),
    ('<cc number="77">', '<cc number="76">', "two meanings"),
    ('parameter="WIDTH" translation="table" translationTable="0,0;0.008,3;1,45"',
     'parameter="WIDTH" translation="table" translationTable="0,0;0.008,3;1,4500"', "is outside 0 to"),
    ('tags="pad-osc1" parameter="WIDTH"', 'tags="cutoff" parameter="WIDTH"', "does nothing on a control"),
    ('tags="pad-osc1" parameter="WIDTH"', 'tags="pad-osc" parameter="WIDTH"', "0 controls are tagged"),
    ('tags="pad-osc1" parameter="WIDTH"', 'tags="pad-wobble" parameter="WIDTH"', "fight over"),
])
def test_validator_catches(tmp_path, old, new, complaint):
    folder = tmp_path / "library"
    shutil.copytree(LIBRARY, folder)
    preset = folder / INIT
    text = preset.read_text(encoding="utf-8")
    assert old in text
    preset.write_text(text.replace(old, new, 1), encoding="utf-8")
    assert any(complaint in problem for problem in validate.Checker(preset).run())
