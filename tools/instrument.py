"""Write the presets and the library description from the control table."""

import xml.etree.ElementTree as ET
from pathlib import Path

import controls as c
from patches import PATCHES, WAVES

VERSION = "2.0.0"
LIBRARY = "modSynth 2"
MIN_PLAYER = "1.43.0"

IVORY, INK, WELL, RED, GLASS, PHOSPHOR = "FFF1ECDD", "FF141210", "FF0D1211", "FFB5452F", "FF10201C", "FFA6F2B8"


def add(parent, tag, **attributes):
    return ET.SubElement(parent, tag, {k: str(v) for k, v in attributes.items()})


def number(value):
    return f"{value:g}"


def add_bindings(parent, bindings):
    for attributes in bindings:
        ET.SubElement(parent, "binding", attributes)


def add_styles(ui):
    styles = add(ui, "controlStyles")
    for look, cap in (("plain", "cap"), ("centre", "cap"), ("depth", "cap-red"), ("main", "cap-main")):
        style = add(styles, "knobStyle", id=f"knob-{look}")
        if look != "main":  # the cutoff knob has a scale in hertz, painted on the panel
            add(style, "ticks", count=11, r1=43, r2=48, width=1.6, color=IVORY, opacity=0.75)
        if look == "centre":
            add(style, "ticks", count=3, r1=40.5, r2=50, width=2.4, color=IVORY)
        # The disc is what remains if the cap image cannot be read.
        add(style, "circle", r=35, fill=INK)
        # The cap never turns, so its light never turns either. Only the pointer moves.
        add(style, "image", path=f"Images/{cap}.png", x=12, y=12, w=76, h=76)
        inner, outer, width = (12, 33, 5) if look != "main" else (20, 34.5, 2.6)
        add(style, "pointer", shape="rounded", r1=inner, r2=outer, width=width, color=IVORY)
    style = add(styles, "sliderStyle", id="fader")
    add(style, "ticks", count=6, thickness=56, width=2, color=IVORY, opacity=0.55)
    track = add(style, "track", thickness=14, radius=50, fill=WELL)
    add(track, "innerShadow", dx=0, dy=0, blur=3, color="CC000000")
    # Slider styles are shown turned, so the thumb is shaded the same on both sides.
    thumb = add(style, "thumb", length=36, thickness=66, radius=16, fill=INK, outlineColor="FF3A3632", outlineWidth=2)
    add(thumb, "shadow", dx=0, dy=0, blur=5, color="AA000000")
    add(style, "thumb", length=5, thickness=58, radius=20, fill=IVORY)
    for name, pictures in (("slope", ("slope-24", "slope-12")), ("drive-on", ("drive-off", "drive-on"))):
        style = add(styles, "buttonStyle", id=f"button-{name}")
        for state, picture in enumerate(pictures):
            add(style, "image", path=f"Images/{picture}.png", x=0, y=0, w=100, h=100, state=state)


def add_control(tab, control, value):
    shared = dict(x=control.x, y=control.y, width=control.w, height=control.h, tags=control.tag)
    if control.tip:
        shared["tooltip"] = control.tip
    if control.kind == "menu":
        node = add(tab, "menu", **shared, value=int(value), textColor=IVORY, backgroundColor=WELL,
                   highlightedTextColor=INK, highlightedBackgroundColor=IVORY, textSize=15, hAlign="left")
        for text, bindings in control.options:
            add_bindings(add(node, "option", name=text), bindings)
    elif control.kind == "button":
        node = add(tab, "button", **shared, style="text", value=int(value), controlStyle=f"button-{control.tag}")
        for text, bindings in control.options:
            add_bindings(add(node, "state", name=text), bindings)
    else:
        look = "fader" if control.kind == "fader" else f"knob-{control.look}"
        node = add(
            tab, "control", **shared, parameterName=control.name,
            style="linear_vertical" if control.kind == "fader" else "rotary_vertical_drag",
            controlStyle=look, valueType="integer" if control.whole else "float",
            minValue=number(control.low), maxValue=number(control.high), value=number(value),
            defaultValue=number(control.default), textColor=IVORY,
            trackForegroundColor=RED if control.look == "depth" else IVORY, trackBackgroundColor=INK,
        )
        add_bindings(node, control.bindings)


def add_ui(root, values):
    ui = add(root, "ui", width=c.WIDTH, height=c.HEIGHT, bgColor="FF2B3A38")
    add_styles(ui)
    tab = add(ui, "tab", name="main")
    add(tab, "image", x=0, y=0, width=c.WIDTH, height=c.HEIGHT, path="Images/panel.png", aspectRatioMode="stretch")
    x, y, w, h = c.SCOPE
    add(tab, "oscilloscope", x=x, y=y, width=w, height=h, backgroundColor=GLASS, waveColor=PHOSPHOR,
        lineThickness=2, showCenterLine="false")
    add(tab, "image", x=x, y=y, width=w, height=h, path="Images/graticule.png", aspectRatioMode="stretch")
    for control in c.CONTROLS:
        add_control(tab, control, values[control.tag])


def add_groups(root, volume, values):
    # No envelope attributes on a single group: one there would cut it off from the amp faders.
    groups = add(root, "groups", volume=number(volume), attack=0.005, decay=0.5, sustain=0.75, release=0.3,
                 ampVelTrack=0.4, glideTime=0.05, glideMode="off", glideRetrigger="true", returnToHeldNote="true")
    pulse_chosen = values["osc3-table"] == 1
    table = dict(waveform="wavetable", wavetableFrameSize=2048)
    layout = (
        # The menus write the wave to the group. The guide lets the innermost setting win,
        # so a wave on the <oscillator> itself would silently switch the menus off.
        ("Osc 1", dict(waveform=WAVES[values["osc1-wave"] - 1].lower()), dict()),
        ("Osc 2", dict(waveform=WAVES[values["osc2-wave"] - 1].lower()), dict()),
        ("Osc 3 pulse", dict(enabled=str(pulse_chosen).lower(), wavetablePosition=0),
         dict(table, wavetableFile="Wavetables/pulse.wav")),
        ("Osc 3 sync", dict(enabled=str(not pulse_chosen).lower(), wavetablePosition=0),
         dict(table, wavetableFile="Wavetables/sync.wav")),
        ("Noise", dict(), dict(waveform="noise")),
    )
    for name, extra, source in layout:
        node = add(groups, "group", name=name, polyphony=8, **extra)
        add(node, "oscillator", **source)
        # Filters live in the group, so every note has its own pair.
        effects = add(node, "effects")
        add(effects, "effect", type="lowpass", frequency=1600, resonance=0.8)
        add(effects, "effect", type="lowpass", frequency=1600, resonance=0.54, enabled="true")


def add_effects(root):
    effects = add(root, "effects")
    add(effects, "effect", type="wave_shaper", drive=1, driveBoost=0, outputLevel=1, highQuality="true", enabled="false")
    add(effects, "effect", type="chorus", mix=0, modDepth=0.25, modRate=0.4)
    add(effects, "effect", type="delay", delayTime=0.35, feedback=0.35, stereoOffset=0.02, feedbackCutoff=3500, wetLevel=0)
    add(effects, "effect", type="reverb", roomSize=0.6, damping=0.45, wetLevel=0)


def add_modulators(root):
    node = add(root, "modulators")

    def envelope(name, bindings):
        env = add(node, "envelope", tags=name, attack=0.005, decay=0.5, sustain=0.35, release=0.3, modAmount=0, scope="voice")
        add_bindings(env, bindings)

    def lfo(name, bindings):
        add_bindings(add(node, "lfo", tags=name, shape="sine", frequency=5, modAmount=0, scope="global"), bindings)

    def moved(bindings, how):
        return [dict(b, modBehavior=how) for b in bindings]

    envelope("env-cutoff", moved(c.filters("FX_FILTER_FREQUENCY", (0, 1), low=0, high=9000), "add"))
    envelope("env-shape", moved(c.group("OSCILLATOR_WAVETABLE_POSITION", c.SWEEP, "general", low=0, high=1), "add"))
    vibrato = moved(c.group("GROUP_TUNING", c.PITCHED, low=-1, high=1), "add")
    lfo("lfo-pitch", vibrato)
    lfo("lfo-cutoff", moved(c.filters("FX_FILTER_FREQUENCY", (0, 1), low=-3000, high=3000), "modulate"))
    lfo("lfo-shape", moved(c.group("OSCILLATOR_WAVETABLE_POSITION", c.SWEEP, "general", low=-0.5, high=0.5), "add"))
    # The wheel has its own LFO: 5 Hz whatever the panel says, and no fight with To pitch.
    lfo("lfo-wheel", vibrato)
    velocity = add(node, "midiVelocity", tags="velocity", modAmount=0, scope="voice")
    add_bindings(velocity, moved(c.filters("FX_FILTER_FREQUENCY", (0, 1), low=0, high=2500), "add"))


def add_midi(root):
    midi = add(root, "midi")
    wheel = add(midi, "cc", number=1)
    add_bindings(wheel, c.modulators("MOD_AMOUNT", [c.LFO_WHEEL], high=0.5))
    for controller, tag in sorted(c.MIDI.items()):
        control = c.BY_TAG[tag]
        add_bindings(add(midi, "cc", number=controller), [
            c.bind("control", "ui", "VALUE", low=control.low, high=control.high, tags=tag)
        ])


def preset(patch):
    root = ET.Element("DecentSampler", minVersion=MIN_PLAYER)
    add_ui(root, patch["values"])
    add_groups(root, patch["volume"], patch["values"])
    add_effects(root)
    add_modulators(root)
    add_midi(root)
    return root


def library():
    root = ET.Element("DecentSamplerLibraryInfo", name=LIBRARY, version=VERSION, coverArt="Images/cover.png")
    shelf = add(root, "presetMenu")
    for folder in ("Bass", "Lead", "Keys", "Pad"):
        menu = add(shelf, "menu", name=folder)
        for patch in PATCHES:
            if patch["folder"] == folder:
                add(menu, "preset", file=f"{patch['name']}.dspreset")
    return root


def write(path, root):
    ET.indent(root, "  ")
    text = ET.tostring(root, encoding="unicode")
    path.write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n{text}\n', encoding="utf-8", newline="\n")


def build(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for patch in PATCHES:
        write(folder / f"{patch['name']}.dspreset", preset(patch))
    write(folder / "DSLibraryInfo.xml", library())
