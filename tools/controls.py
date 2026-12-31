"""Every control on the panel: where it sits, what it is called, what it moves.

The preset writer, the panel painter, the preview and the checks all read this
table, so a control cannot be drawn in one place and wired in another.
"""

from dataclasses import dataclass, field

VERSION = "2.2.0"

WIDTH, HEIGHT = 1040, 680
# The player lays its keyboard over the bottom of the panel. 464 stays clear of it.
FLOOR = 464

# Group order. Bindings address groups by this index.
OSC1, OSC2, PULSE, SYNC, NOISE = range(5)
GROUPS = range(5)
PITCHED = (OSC1, OSC2, PULSE, SYNC)
SWEEP = (PULSE, SYNC)

# Modulator order. Bindings address modulators by this index.
(ENV_CUTOFF, ENV_SHAPE, LFO_PITCH, LFO_CUTOFF, LFO_SHAPE, LFO_WHEEL, VEL_CUTOFF,
 PAD_PITCH, PAD_OSC3, PAD_CUTOFF, PAD_RESO, PAD_NOISE, WOBBLE, PAD_WOBBLE, PAD_GROWL) = range(15)
ENVELOPES = (ENV_CUTOFF, ENV_SHAPE)
LFOS = (LFO_PITCH, LFO_CUTOFF, LFO_SHAPE)  # the wheel, Wobble and Growl keep rates of their own

# Instrument effects, in signal order.
DRIVE, CHORUS, DELAY, REVERB = range(4)

CUTOFF_LOW, CUTOFF_HIGH = 30.0, 18000.0


def cutoff_hz(position):
    return CUTOFF_LOW * (CUTOFF_HIGH / CUTOFF_LOW) ** position


def cutoff_position(hz):
    from math import log

    return log(hz / CUTOFF_LOW) / log(CUTOFF_HIGH / CUTOFF_LOW)


def curve(points):
    return ";".join(f"{x:g},{y:g}" for x, y in points)


CUTOFF_CURVE = curve((i / 24, round(cutoff_hz(i / 24), 1)) for i in range(25))
# Depth knobs start gently: half way up gives an eighth of the range.
DEPTH_CURVE = curve((i / 8, round((i / 8) ** 3, 4)) for i in range(9))
# How far the filter envelope reaches: straight enough to be heard from the first quarter on.
REACH_CURVE = curve((i / 16, round((i / 16) ** 2, 5)) for i in range(17))
RATE_CURVE = curve((i / 12, round(0.05 * 400 ** (i / 12), 3)) for i in range(13))
# Seconds: 5 ms after a tenth of the travel, 0.65 s half way, 6 s at the end.
TIME_CURVE = curve((i / 10, round(0.001 + 6 * (i / 10) ** 3.2, 4)) for i in range(11))
GLIDE_CURVE = curve((i / 8, round(0.005 + 1.495 * (i / 8) ** 2.5, 4)) for i in range(9))
DELAY_CURVE = curve((i / 8, round(0.05 + 0.95 * (i / 8) ** 1.6, 4)) for i in range(9))


# Rises early, so that the first half of the knob is heard as well as the second.
ROOM_CURVE = "0,0;0.25,0.23;0.5,0.43;0.75,0.58;1,0.7"


def bind(type_, level, parameter, low=0, high=1, table=None, value=None, **target):
    attributes = {"type": type_, "level": level}
    attributes.update({key: str(index) for key, index in target.items()})
    attributes["parameter"] = parameter
    if value is not None:
        attributes.update(translation="fixed_value", translationValue=str(value))
    elif table:
        attributes.update(translation="table", translationTable=table)
    else:
        attributes.update(translation="linear", translationOutputMin=f"{low:g}", translationOutputMax=f"{high:g}")
    return attributes


def reshape(binding, table):
    """The same binding along another curve."""
    kept = {key: value for key, value in binding.items() if not key.startswith("translation")}
    return dict(kept, translation="table", translationTable=table)


def group(parameter, groups, kind="amp", **how):
    return [bind(kind, "group", parameter, groupIndex=g, **how) for g in groups]


def modulators(parameter, indexes, **how):
    return [bind("modulator", "instrument", parameter, modulatorIndex=m, **how) for m in indexes]


def effect(parameter, index, **how):
    return [bind("effect", "instrument", parameter, effectIndex=index, **how)]


def filters(parameter, stages, **how):
    return [
        bind("effect", "group", parameter, groupIndex=g, effectIndex=stage, **how)
        for g in GROUPS
        for stage in stages
    ]


@dataclass
class Control:
    tag: str
    name: str
    label: str
    kind: str  # knob, fader, menu, button
    x: int
    y: int
    w: int
    h: int
    default: float
    bindings: list = field(default_factory=list)
    options: list = field(default_factory=list)  # menu and button: (text, bindings)
    low: float = 0
    high: float = 1
    whole: bool = False
    look: str = "plain"  # plain, centre, depth, main
    tip: str = ""

    @property
    def centre(self):
        return self.x + self.w / 2, self.y + self.h / 2


def knob(tag, name, label, x, y, default, bindings, size=52, **more):
    return Control(tag, name, label, "knob", x, y, size, size, default, bindings, **more)


def fader(tag, name, label, x, default, bindings, tip=""):
    return Control(tag, name, label, "fader", x, 318, 48, 140, default, bindings, tip=tip)


def menu(tag, name, label, x, y, options, tip=""):
    return Control(tag, name, label, "menu", x, y, 108, 40, 1, options=options, tip=tip)


def button(tag, name, label, x, y, default, options, tip=""):
    return Control(tag, name, label, "button", x, y, 72, 40, default, options=options, tip=tip)


def waves(index):
    names = ("Saw", "Square", "Triangle", "Sine")
    return [(n, group("OSCILLATOR_WAVEFORM", [index], "general", value=n.lower())) for n in names]


def table_choice(chosen):
    return [b for g in SWEEP for b in group("ENABLED", [g], value="true" if g == chosen else "false")]


def voice(count, glide, retrigger):
    return group("OSCILLATOR_POLYPHONY", GROUPS, "general", value=count) + [
        bind("amp", "instrument", "GLIDE_MODE", value=glide),
        bind("amp", "instrument", "GLIDE_RETRIGGER", value=retrigger),
    ]


def tune(groups):
    return group("GROUP_TRANSPOSE", groups, low=-24, high=24)


def fine(groups):
    return group("GROUP_TUNING", groups, low=-0.5, high=0.5)


def stage(parameter, indexes, **how):
    if indexes == "amp":
        return [bind("amp", "instrument", parameter, **how)]
    return modulators(parameter, indexes, **how)


SEMITONES = dict(low=-24, high=24, whole=True, look="centre")
CENTS = dict(low=-50, high=50, look="centre")

CONTROLS = [
    # Oscillators
    menu("osc1-wave", "Osc 1 wave", "Osc 1", 20, 60, waves(OSC1)),
    knob("osc1-tune", "Osc 1 tune", "Tune", 144, 54, 0, tune([OSC1]), **SEMITONES,
         tip="Osc 1 tune - semitones, from the next note on"),
    menu("osc2-wave", "Osc 2 wave", "Osc 2", 20, 132, waves(OSC2)),
    knob("osc2-tune", "Osc 2 tune", "Tune", 144, 126, 0, tune([OSC2]), **SEMITONES,
         tip="Osc 2 tune - semitones, from the next note on"),
    knob("osc2-fine", "Osc 2 fine", "Fine", 212, 126, 6, fine([OSC2]), **CENTS,
         tip="Osc 2 fine - up to 50 cents either way"),
    menu("osc3-table", "Osc 3 table", "Osc 3", 20, 204,
         [("Pulse", table_choice(PULSE)), ("Sync", table_choice(SYNC))]),
    knob("osc3-tune", "Osc 3 tune", "Tune", 144, 198, 0, tune(SWEEP), **SEMITONES,
         tip="Osc 3 tune - semitones, from the next note on"),
    knob("osc3-fine", "Osc 3 fine", "Fine", 212, 198, 0, fine(SWEEP), **CENTS,
         tip="Osc 3 fine - up to 50 cents either way"),
    knob("osc3-shape", "Osc 3 shape", "Shape", 280, 198, 0.2,
         group("OSCILLATOR_WAVETABLE_POSITION", SWEEP, "general"),
         tip="Osc 3 shape - narrows the pulse, or raises the sync ratio"),
    knob("env-shape", "Envelope to shape", "Env to shape", 348, 198, 0,
         modulators("MOD_AMOUNT", [ENV_SHAPE]), look="depth",
         tip="Envelope to shape - the filter envelope moves osc 3's shape"),
    # Mixer
    knob("osc1-level", "Osc 1 level", "Osc 1", 300, 54, 0.6, group("AMP_VOLUME", [OSC1])),
    knob("osc2-level", "Osc 2 level", "Osc 2", 372, 54, 0.45, group("AMP_VOLUME", [OSC2])),
    # The tables sit at a lower RMS than a full-scale saw, so this knob reaches further.
    knob("osc3-level", "Osc 3 level", "Osc 3", 300, 126, 0, group("AMP_VOLUME", SWEEP, high=1.8),
         tip="Osc 3 level - at zero, Shape is silent"),
    knob("noise-level", "Noise level", "Noise", 372, 126, 0, group("AMP_VOLUME", [NOISE], high=0.5),
         tip="Noise level"),
    # Filter
    knob("cutoff", "Filter cutoff", "Cutoff", 472, 96, 0.62,
         filters("FX_FILTER_FREQUENCY", (0, 1), table=CUTOFF_CURVE), size=120, look="main",
         tip="Filter cutoff - 30 Hz to 18 kHz"),
    knob("resonance", "Filter resonance", "Resonance", 624, 54, 0.12,
         filters("FX_FILTER_RESONANCE", (0,), low=0.6, high=3.0),  # the Reso pad adds up to 2; the filter takes 5
         tip="Filter resonance"),
    knob("env-cutoff", "Envelope to cutoff", "Env to cutoff", 624, 126, 0.55,
         modulators("MOD_AMOUNT", [ENV_CUTOFF], table=REACH_CURVE), look="depth",
         tip="Envelope to cutoff - how far the filter envelope opens the filter"),
    button("slope", "Filter slope", "Slope", 614, 204, 0,
           [("24 dB", filters("ENABLED", (1,), value="true")),
            ("12 dB", filters("ENABLED", (1,), value="false"))],
           tip="Filter slope - 24 dB cuts harder above the cutoff"),
    # Effects
    # At 0 the shaper runs so low that it stays straight, and the level is made up behind it.
    knob("drive", "Drive", "Drive", 734, 54, 0,
         effect("FX_DRIVE", DRIVE, table="0,0.25;0.05,0.431;0.1,0.742;0.15,1.277;0.2,2.2;0.5,4;1,16")
         + effect("FX_OUTPUT_LEVEL", DRIVE,
                  table="0,4;0.05,2.37;0.1,1.404;0.15,0.831;0.2,0.492;0.25,0.42;0.5,0.3;1,0.15"),
         tip="Drive - clean at the left end"),
    knob("wobble", "Wobble", "Wobble", 838, 54, 0,
         modulators("MOD_AMOUNT", [WOBBLE]), look="depth",
         tip="Wobble - how far the filter swings, five times a second"),
    knob("chorus", "Chorus mix", "Chorus", 942, 54, 0, effect("FX_MIX", CHORUS, high=0.6)),
    knob("delay-time", "Delay time", "Delay time", 734, 126, 0.45,
         effect("FX_DELAY_TIME", DELAY, table=DELAY_CURVE), tip="Delay time - 0.05 to 1 second"),
    knob("delay-feedback", "Delay feedback", "Feedback", 838, 126, 0.4, effect("FX_FEEDBACK", DELAY, high=0.85)),
    knob("delay-mix", "Delay mix", "Delay mix", 942, 126, 0, effect("FX_WET_LEVEL", DELAY, high=0.7)),
    knob("reverb-size", "Reverb size", "Reverb size", 734, 198, 0.6, effect("FX_REVERB_ROOM_SIZE", REVERB)),
    knob("reverb-damping", "Reverb damping", "Damping", 838, 198, 0.45, effect("FX_REVERB_DAMPING", REVERB),
         tip="Reverb damping - darkens the tail"),
    knob("reverb-mix", "Reverb mix", "Reverb mix", 942, 198, 0, effect("FX_REVERB_WET_LEVEL", REVERB, table=ROOM_CURVE),
         tip="Reverb mix - how much room there is"),
    # Voice
    menu("mode", "Voice mode", "Mode", 20, 322,
         [("Poly", voice(8, "off", "true")),
          ("Mono", voice(1, "always", "true")),
          ("Legato", voice(1, "legato", "false"))],
         tip="Voice mode - Mono restarts the envelopes on every note, Legato does not"),
    knob("glide", "Glide time", "Glide", 20, 398, 0.3,
         [bind("amp", "instrument", "GLIDE_TIME", table=GLIDE_CURVE)],
         tip="Glide time - used by Mono and Legato"),
    knob("velocity", "Velocity depth", "Velocity", 76, 398, 0.4,
         [bind("amp", "instrument", "AMP_VEL_TRACK")] + modulators("MOD_AMOUNT", [VEL_CUTOFF], table=DEPTH_CURVE), look="depth",
         tip="Velocity depth - playing harder is louder and brighter"),
    # LFO
    menu("lfo-wave", "LFO wave", "Wave", 152, 322,
         [(n, modulators("SHAPE", LFOS, value=n.lower())) for n in ("Sine", "Triangle", "Saw", "Square")]),
    knob("lfo-rate", "LFO rate", "Rate", 272, 316, 0.77, modulators("FREQUENCY", LFOS, table=RATE_CURVE),
         tip="LFO rate - 0.05 to 20 Hz. Silent until a red LFO knob is up"),
    knob("lfo-pitch", "LFO to pitch", "To pitch", 152, 398, 0,
         modulators("MOD_AMOUNT", [LFO_PITCH], table=DEPTH_CURVE), look="depth",
         tip="LFO to pitch - vibrato at the LFO rate. The mod wheel has its own"),
    knob("lfo-cutoff", "LFO to cutoff", "To cutoff", 212, 398, 0,
         modulators("MOD_AMOUNT", [LFO_CUTOFF], table=DEPTH_CURVE), look="depth",
         tip="LFO to cutoff - how far the LFO sweeps the filter"),
    knob("lfo-shape", "LFO to shape", "To shape", 272, 398, 0,
         modulators("MOD_AMOUNT", [LFO_SHAPE]), look="depth",
         tip="LFO to shape - moves osc 3's shape"),
    # Filter envelope
    fader("filter-attack", "Filter attack", "Attack", 342, 0.1, stage("ENV_ATTACK", ENVELOPES, table=TIME_CURVE)),
    fader("filter-decay", "Filter decay", "Decay", 394, 0.55, stage("ENV_DECAY", ENVELOPES, table=TIME_CURVE)),
    fader("filter-sustain", "Filter sustain", "Sustain", 446, 0.35, stage("ENV_SUSTAIN", ENVELOPES)),
    fader("filter-release", "Filter release", "Release", 498, 0.45, stage("ENV_RELEASE", ENVELOPES, table=TIME_CURVE)),
    # Amp envelope
    fader("amp-attack", "Amp attack", "Attack", 558, 0.1, stage("ENV_ATTACK", "amp", table=TIME_CURVE), tip="Amp attack"),
    fader("amp-decay", "Amp decay", "Decay", 610, 0.55, stage("ENV_DECAY", "amp", table=TIME_CURVE), tip="Amp decay"),
    fader("amp-sustain", "Amp sustain", "Sustain", 662, 0.75, stage("ENV_SUSTAIN", "amp")),
    fader("amp-release", "Amp release", "Release", 714, 0.45, stage("ENV_RELEASE", "amp", table=TIME_CURVE), tip="Amp release"),
]

BY_TAG = {control.tag: control for control in CONTROLS}

# Screen of the live oscilloscope: x, y, width, height.
SCOPE = (800, 316, 200, 60)

TITLES = [
    ("Oscillators", 142, 14), ("Mixer", 362, 14), ("Filter", 569, 14), ("Effects", 864, 14),
    ("Voice", 74, 278), ("LFO", 238, 278), ("Filter envelope", 444, 278), ("Amp envelope", 660, 278),
]

# Engraved lines between the sections: x1, y1, x2, y2. Oscillator 3's row runs on
# under the mixer, so its shape knobs stay on its own line.
RULES = [
    (282, 18, 282, 178), (282, 178, 440, 178), (440, 18, 440, 252), (700, 18, 700, 252),
    (20, 264, 1020, 264),
    (140, 282, 140, 458), (336, 282, 336, 458), (552, 282, 552, 458), (768, 282, 768, 458),
]

# MIDI controllers that move a panel control. The mod wheel (1) is wired in instrument.py.
# 70 to 77 are the eight knobs of an Akai MPK mini mk3 as it leaves the factory.
MIDI = {
    5: "glide", 70: "cutoff", 71: "resonance", 72: "env-cutoff", 73: "wobble",
    74: "amp-attack", 75: "amp-release", 76: "drive", 77: "reverb-mix", 91: "reverb-mix", 93: "chorus",
}
KNOBS = range(70, 78)


def knob_number(tag):
    """The number of the device's knob that turns this control, or None."""
    return next((number - 69 for number in KNOBS if MIDI[number] == tag), None)


# Its pads, bank A, while its CC button is lit. A pad sends how hard it is hit and 0 when it is
# let go, so it never writes to a panel control: letting go would drag that control to its lowest.
# Each pad moves something of its own that rests where it changes nothing.


@dataclass
class Pad:
    """A push on the sound for as long as a finger is on the pad."""

    tag: str
    name: str  # as written in its cell on the panel
    does: str
    modulator: int | None  # None: the pad writes straight to `direct`
    soft: float = 0  # depth for the lightest touch
    direct: list = field(default_factory=list)

    @property
    def table(self):
        return curve([(0, 0), (0.008, self.soft), (1, 1)])


PADS = {
    16: Pad("osc1", "Osc 1 up", "Bends oscillator 1 up, to an octave", None,
            direct=group("GROUP_TUNING", [OSC1], low=0, high=12)),
    17: Pad("wobble", "Wobble", "Swings the filter, five times a second", PAD_WOBBLE, 0.25),
    18: Pad("osc23", "Osc 2+3", "Bends oscillators 2 and 3 up, to an octave", PAD_PITCH, 0.08),
    19: Pad("osc3", "Osc 3 in", "Brings in oscillator 3", PAD_OSC3, 0.25),
    20: Pad("cutoff", "Cutoff", "Opens the filter", PAD_CUTOFF, 0.08),
    21: Pad("reso", "Reso", "Gives the filter an edge", PAD_RESO, 0.2),
    22: Pad("growl", "Growl", "Shakes the filter, 25 times a second", PAD_GROWL, 0.25),
    23: Pad("noise", "Noise", "Adds noise", PAD_NOISE, 0.2),
}
# Rows of cells from top to bottom, as the pads lie on the device: CC 16 to 19 is the lower row.
PAD_ROWS = ((20, 21, 22, 23), (16, 17, 18, 19))
CELL_W, CELL_H = 53, 33


def cells():
    """Each pad's cell on the panel: controller, x, y."""
    for row, numbers in enumerate(PAD_ROWS):
        for column, number in enumerate(numbers):
            yield number, 784 + 60 * column, 390 + 39 * row


def cell_bar(x, y):
    """Where a cell's bar runs when the pad is hit as hard as it goes: x, y, width, height."""
    return x + 4, y + CELL_H - 11, CELL_W - 8, 7


def hint(tag):
    """The knob of an MPK mini that moves this control, for its tooltip."""
    number = knob_number(tag)
    return f"MPK mini: knob {number}" if number else ""


def inverse(table, target):
    """Knob position that a table curve turns into `target`."""
    points = [tuple(map(float, p.split(","))) for p in table.split(";")]
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if y0 <= target <= y1:
            return round(x0 + (x1 - x0) * (target - y0) / (y1 - y0), 3)
    raise ValueError(f"{target} is outside the curve")
