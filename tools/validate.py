"""Check the finished library against the Decent Sampler guide.

The tables below were copied by hand from the developer guide for player
1.49.0 (github.com/DecentSamples/DecentSampler-Developers-Guide). Decent Sampler
ignores what it does not know without a word; v1 shipped three dead knobs that
way. Here an unknown name is an error.

The checks read the files, never the player. They cannot say how it sounds.
"""

import struct
import xml.etree.ElementTree as ET
from pathlib import Path

GUIDE = "1.49.0"

PLACE = {"x", "y", "width", "height"}
FILL = {"fill", "fill2", "gradient", "gradientAngle", "sheens", "grain", "outlineColor", "outlineWidth"}
AMP = {"attack", "decay", "sustain", "release", "ampVelTrack", "glideTime", "glideMode", "glideRetrigger",
       "returnToHeldNote", "polyphony", "volume"}

# Element: (allowed attributes, required attributes, allowed parents)
ELEMENTS = {
    "DecentSampler": ({"minVersion", "limiterStyle"}, set(), {None}),
    "ui": ({"coverArt", "bgImage", "bgColor", "width", "height"}, {"bgColor", "width", "height"}, {"DecentSampler"}),
    "controlStyles": ({"path"}, set(), {"ui"}),
    "knobStyle": ({"id", "startAngle", "endAngle"}, {"id"}, {"controlStyles"}),
    "sliderStyle": ({"id"}, {"id"}, {"controlStyles"}),
    "buttonStyle": ({"id"}, {"id"}, {"controlStyles"}),
    "ticks": ({"count", "r1", "r2", "thickness", "width", "color", "lit", "litColor", "opacity"}, set(), {"knobStyle", "sliderStyle"}),
    "circle": ({"r", "cx", "cy", "opacity", "rotate", "show", "state"} | FILL, set(), {"knobStyle", "buttonStyle"}),
    "pointer": ({"shape", "r1", "r2", "width", "color", "opacity"}, set(), {"knobStyle"}),
    "track": ({"thickness", "radius", "opacity", "color"} | FILL, set(), {"sliderStyle"}),
    "thumb": ({"length", "thickness", "radius", "opacity"} | FILL, set(), {"sliderStyle"}),
    "shadow": ({"dx", "dy", "blur", "color"}, set(), {"thumb", "track", "circle", "pointer"}),
    "innerShadow": ({"dx", "dy", "blur", "color"}, set(), {"thumb", "track", "circle", "pointer"}),
    "tab": ({"name"}, set(), {"ui"}),
    "control": (PLACE | {"parameterName", "style", "showLabel", "label", "minValue", "maxValue", "value", "defaultValue",
                         "valueType", "textColor", "textSize", "trackForegroundColor", "trackBackgroundColor", "tags",
                         "tooltip", "controlStyle"}, PLACE | {"parameterName"}, {"tab"}),
    "menu": (PLACE | {"value", "tags", "textColor", "backgroundColor", "highlightedTextColor", "highlightedBackgroundColor",
                      "vAlign", "hAlign", "tooltip", "textSize", "placeholderText"}, PLACE, {"tab"}),
    "option": ({"name"}, {"name"}, {"menu"}),
    "button": (PLACE | {"value", "style", "controlStyle", "tags", "tooltip"}, PLACE, {"tab"}),
    "state": ({"name", "mainImage", "hoverImage", "clickImage"}, {"name"}, {"button"}),
    "oscilloscope": (PLACE | {"backgroundColor", "waveColor", "lineThickness", "showCenterLine"}, PLACE, {"tab"}),
    "rectangle": (PLACE | {"fillColor", "borderColor", "borderThickness", "visible", "tags"}, PLACE, {"tab"}),
    "groups": (AMP, set(), {"DecentSampler"}),
    "group": (AMP | {"name", "enabled", "tags", "waveform", "wavetablePosition", "groupTuning", "transpose"}, set(), {"groups"}),
    "oscillator": ({"waveform", "wavetableFile", "wavetableFrameSize", "wavetablePosition"}, set(), {"group"}),
    "effects": (set(), set(), {"DecentSampler", "group"}),
    "modulators": (set(), set(), {"DecentSampler"}),
    "envelope": ({"tags", "attack", "decay", "sustain", "release", "modAmount", "scope"}, set(), {"modulators"}),
    "lfo": ({"tags", "shape", "frequency", "modAmount", "scope", "trigger", "delayTime"}, set(), {"modulators"}),
    "midiVelocity": ({"tags", "modAmount", "scope"}, set(), {"modulators"}),
    "midi": (set(), set(), {"DecentSampler"}),
    "cc": ({"number"}, {"number"}, {"midi"}),
}
IMAGE = {
    "tab": (PLACE | {"path", "aspectRatioMode", "opacity", "tooltip"}, PLACE | {"path"}),
    "knobStyle": ({"path", "x", "y", "w", "h", "opacity", "rotate", "show"}, {"path"}),
    "buttonStyle": ({"path", "x", "y", "w", "h", "opacity", "state", "show"}, {"path"}),
}

# Effect type: attribute -> range, or None where any documented word is fine.
EFFECTS = {
    "lowpass": {"frequency": (0, 22000), "resonance": (0.001, 5)},
    "wave_shaper": {"drive": (1, 1000), "driveBoost": (0, 1), "outputLevel": (0, 1), "highQuality": None},
    "chorus": {"mix": (0, 1), "modDepth": (0, 1), "modRate": (0, 10)},
    "delay": {"delayTime": (0, 20), "feedback": (0, 1), "stereoOffset": (-10, 10), "feedbackCutoff": (20, 22000), "wetLevel": (0, 1)},
    "reverb": {"roomSize": (0, 1), "damping": (0, 1), "wetLevel": (0, 1)},
}
# Which effect types take which binding.
EFFECT_BINDINGS = {
    "FX_FILTER_FREQUENCY": ({"lowpass"}, (0, 22000)),
    "FX_FILTER_RESONANCE": ({"lowpass"}, (0, 5)),
    "FX_DRIVE": ({"wave_shaper"}, (0, 1000)),
    "FX_OUTPUT_LEVEL": ({"wave_shaper"}, (0, 8)),
    "FX_MIX": ({"chorus"}, (0, 1)),
    "FX_DELAY_TIME": ({"delay"}, (0, 1)),
    "FX_FEEDBACK": ({"delay"}, (0, 1)),
    "FX_WET_LEVEL": ({"delay"}, (0, 1)),
    "FX_REVERB_ROOM_SIZE": ({"reverb"}, (0, 1)),
    "FX_REVERB_DAMPING": ({"reverb"}, (0, 1)),
    "FX_REVERB_WET_LEVEL": ({"reverb"}, (0, 1)),
    "ENABLED": (set(EFFECTS), {"true", "false"}),
}
WAVEFORMS = {"sine", "saw", "square", "triangle", "noise", "white_noise", "pluck1", "wavetable", "harmonic", "fm6op"}
SHAPES = {"sine", "saw", "square", "triangle"}
BOOLEAN = {"true", "false"}
TIME = (0, 10)

# (type, level, parameter) -> allowed range or words
BINDINGS = {
    ("amp", "instrument", "AMP_VEL_TRACK"): (0, 1),
    ("amp", "instrument", "ENV_ATTACK"): TIME,
    ("amp", "instrument", "ENV_DECAY"): (0, 25),
    ("amp", "instrument", "ENV_SUSTAIN"): (0, 1),
    ("amp", "instrument", "ENV_RELEASE"): (0, 25),
    ("amp", "instrument", "GLIDE_TIME"): TIME,
    ("amp", "instrument", "GLIDE_MODE"): {"off", "always", "legato"},
    ("amp", "instrument", "GLIDE_RETRIGGER"): BOOLEAN,
    ("amp", "group", "ENABLED"): BOOLEAN,
    ("amp", "group", "AMP_VOLUME"): (0, 16),
    ("amp", "group", "GROUP_TUNING"): (-36, 36),
    ("amp", "group", "GROUP_TRANSPOSE"): (-48, 48),
    ("general", "group", "OSCILLATOR_WAVEFORM"): WAVEFORMS,
    ("general", "group", "OSCILLATOR_POLYPHONY"): (1, 1000),
    ("general", "group", "OSCILLATOR_WAVETABLE_POSITION"): (0, 1),
    ("modulator", "instrument", "MOD_AMOUNT"): (0, 1),
    ("modulator", "instrument", "FREQUENCY"): (0, 22000),
    ("modulator", "instrument", "SHAPE"): SHAPES,
    ("modulator", "instrument", "ENV_ATTACK"): TIME,
    ("modulator", "instrument", "ENV_DECAY"): (0, 25),
    ("modulator", "instrument", "ENV_SUSTAIN"): (0, 1),
    ("modulator", "instrument", "ENV_RELEASE"): (0, 25),
    ("control", "ui", "VALUE"): (-1e9, 1e9),
    ("control", "ui", "WIDTH"): (0, 1040),
}
BINDING_ATTRIBUTES = {"type", "level", "parameter", "groupIndex", "effectIndex", "modulatorIndex", "tags", "translation",
                      "translationOutputMin", "translationOutputMax", "translationTable", "translationValue", "modBehavior"}
# Appendix B lists wavetable position as not modulatable, yet says an LFO or envelope can
# drive it, and the groups chapter shows one doing so. Kept, and named in the README.
MODULATED = {"AMP_VOLUME", "GROUP_TUNING", "FX_FILTER_FREQUENCY", "FX_FILTER_RESONANCE", "OSCILLATOR_WAVETABLE_POSITION"}

NEEDS = {  # what this library uses -> first player version that has it
    "controlStyles": "1.43.0", "GROUP_TRANSPOSE": "1.41.0", "GLIDE_RETRIGGER": "1.41.0",
    "feedbackCutoff": "1.34.0", "modulate": "1.23.3", "wavetable": "1.20.0",
}


def version(text):
    return tuple(int(part) for part in text.split("."))


def outputs(binding):
    """Every value a binding can send at the ends and corners of its travel."""
    how = binding.get("translation", "linear")
    if how == "fixed_value":
        return [binding.get("translationValue")]
    if how == "table":
        return [float(pair.split(",")[1]) for pair in binding.get("translationTable").split(";")]
    return [float(binding.get("translationOutputMin")), float(binding.get("translationOutputMax"))]


def target(binding):
    """What a binding writes to, as a tuple that is equal for equal targets."""
    keys = ("type", "level", "parameter", "groupIndex", "effectIndex", "modulatorIndex", "tags")
    return tuple(binding.get(key) for key in keys)


def key_of(binding):
    return binding.get("type"), binding.get("level"), binding.get("parameter")


class Checker:
    def __init__(self, path):
        self.path = Path(path)
        self.problems = []
        try:
            self.root = ET.parse(self.path).getroot()
        except ET.ParseError as error:
            self.root = None
            self.say(f"not valid XML: {error}")

    def say(self, text):
        self.problems.append(f"{self.path.name}: {text}")

    def in_range(self, value, allowed, where):
        if isinstance(allowed, set):
            if str(value) not in allowed:
                self.say(f"{where}: {value!r} is not one of {sorted(allowed)}")
            return
        try:
            value = float(value)
        except (TypeError, ValueError):
            return self.say(f"{where}: {value!r} is not a number")
        if not allowed[0] <= value <= allowed[1]:
            self.say(f"{where}: {value:g} is outside {allowed[0]:g} to {allowed[1]:g}")

    def file(self, name, where):
        folder = self.path.parent
        for part in Path(name).parts:
            if not folder.is_dir() or part not in {entry.name for entry in folder.iterdir()}:
                return self.say(f"{where}: no file {name!r} (names are case-sensitive)")
            folder = folder / part

    def elements(self, node, parent=None):
        tag = node.tag
        if tag == "binding":
            allowed, required = BINDING_ATTRIBUTES, {"type", "level", "parameter"}
        elif tag == "image" and parent in IMAGE:
            allowed, required = IMAGE[parent]
        elif tag == "effect":
            kind = node.get("type")
            if kind not in EFFECTS:
                self.say(f"unknown effect type {kind!r}")
                return
            allowed, required = {"type", "enabled", "tags"} | set(EFFECTS[kind]), {"type"}
            for name, limits in EFFECTS[kind].items():
                if limits and node.get(name) is not None:
                    self.in_range(node.get(name), limits, f"{kind} {name}")
        elif tag in ELEMENTS:
            allowed, required, parents = ELEMENTS[tag]
            if parent not in parents:
                self.say(f"<{tag}> does not belong in <{parent}>")
        else:
            self.say(f"unknown element <{tag}>")
            return
        for name in set(node.keys()) - allowed:
            self.say(f"<{tag}> has no attribute {name!r}")
        for name in required - set(node.keys()):
            self.say(f"<{tag}> needs {name!r}")
        for name in ("path", "wavetableFile", "coverArt"):
            if node.get(name):
                self.file(node.get(name), f"<{tag}>")
        for name, value in node.items():
            if name.lower().endswith("color") or name in ("fill", "fill2"):
                if len(value) != 8 or any(ch not in "0123456789ABCDEFabcdef" for ch in value):
                    self.say(f"<{tag}> {name}={value!r} is not an 8-digit colour")
        for child in node:
            self.elements(child, tag)

    def binding(self, node, where, modulator=False):
        key = key_of(node)
        groups, effects = self.root.findall("groups/group"), self.root.findall("effects/effect")
        if key[0] == "effect":
            if key[2] not in EFFECT_BINDINGS:
                return self.say(f"{where}: unknown effect parameter {key[2]!r}")
            kinds, allowed = EFFECT_BINDINGS[key[2]]
            if key[1] == "group":
                if not self.index(node, "groupIndex", groups, where):
                    return
                effects = groups[int(node.get("groupIndex"))].findall("effects/effect")
            if not self.index(node, "effectIndex", effects, where):
                return
            kind = effects[int(node.get("effectIndex"))].get("type")
            if kind not in kinds:
                self.say(f"{where}: {key[2]} does nothing on a {kind} effect")
        elif key not in BINDINGS:
            return self.say(f"{where}: unknown binding {key}")
        else:
            allowed = BINDINGS[key]
            if key[1] == "group" and not self.index(node, "groupIndex", groups, where):
                return
            if key[0] == "modulator" and not self.index(node, "modulatorIndex", list(self.root.find("modulators")), where):
                return
            if key[0] == "control":
                found = [c for c in self.root.find("ui/tab") if c.get("tags") == node.get("tags")]
                if len(found) != 1:
                    return self.say(f"{where}: {len(found)} controls are tagged {node.get('tags')!r}")
                if (key[2] == "WIDTH") != (found[0].tag == "rectangle"):
                    return self.say(f"{where}: {key[2]} does nothing on a {found[0].tag}")
                if key[2] == "WIDTH":
                    allowed = 0, float(self.root.find("ui").get("width")) - float(found[0].get("x"))
                else:
                    allowed = self.travel(found[0])
                if found[0].tag in ("menu", "button") and any(float(value) % 1 for value in outputs(node)):
                    self.say(f"{where}: a {found[0].tag} counts in whole numbers")
        if node.get("translation") == "table":
            inputs = [float(pair.split(",")[0]) for pair in node.get("translationTable").split(";")]
            if inputs != sorted(set(inputs)) or (inputs[0], inputs[-1]) != (0, 1):
                self.say(f"{where}: table inputs must rise from 0 to 1")
        if modulator:
            if key[2] not in MODULATED:
                self.say(f"{where}: {key[2]} cannot be modulated")
            if node.get("modBehavior") not in {"add", "modulate", "multiply", "set"}:
                self.say(f"{where}: modBehavior missing")
        else:
            for value in outputs(node):
                self.in_range(value, allowed, f"{where} -> {key[2]}")

    @staticmethod
    def travel(control):
        """The values a control can take. A menu counts its lines from 1, a button its states from 0."""
        if control.tag == "menu":
            return 1, len(control)
        if control.tag == "button":
            return 0, len(control) - 1
        return float(control.get("minValue")), float(control.get("maxValue"))

    def index(self, node, name, items, where):
        value = node.get(name)
        if value is None or not value.isdigit() or int(value) >= len(items):
            self.say(f"{where}: {name}={value} points at nothing")
            return False
        return True

    def bindings(self):
        owners = {}
        for control in self.root.find("ui/tab"):
            name = control.get("tags") or control.tag
            sets = [set(map(target, part.findall("binding"))) for part in control if part.tag in ("option", "state")]
            if any(s != sets[0] for s in sets):
                self.say(f"{name}: every choice must set the same things")
            found = list(control.iter("binding"))
            if control.tag in ("control", "menu", "button") and not found:
                self.say(f"{name}: moves nothing")
            for node in found:
                self.binding(node, name)
                owners.setdefault(target(node), set()).add(name)
        for number, modulator in enumerate(self.root.find("modulators")):
            for node in modulator.iter("binding"):
                self.binding(node, f"modulator {number}", modulator=True)
        numbers = [controller.get("number") for controller in self.root.find("midi")]
        for number in sorted({n for n in numbers if numbers.count(n) > 1}):
            self.say(f"CC {number} has two meanings")
        for controller in self.root.find("midi"):
            for node in controller:
                name, what = f"CC {controller.get('number')}", target(node)
                self.binding(node, name)
                # Two numbers may turn the same panel control: it shows whichever moved last.
                if key_of(node) != ("control", "ui", "VALUE"):
                    owners.setdefault(what, set()).add(name)
        for what, names in owners.items():
            if len(names) > 1:
                self.say(f"{' and '.join(sorted(names))} fight over {what[2]}")

    def values(self):
        names, styles = set(), {s.get("id"): s.tag for s in self.root.find("ui/controlStyles")}
        for control in self.root.find("ui/tab"):
            name = control.get("parameterName") or control.get("tags")
            if control.tag == "control":
                self.in_range(control.get("value"), (float(control.get("minValue")), float(control.get("maxValue"))), name)
                if name in names:
                    self.say(f"two controls are called {name!r}")
                names.add(name)
                wanted = "sliderStyle" if control.get("style").startswith("linear") else "knobStyle"
                if styles.get(control.get("controlStyle")) != wanted:
                    self.say(f"{name}: style {control.get('controlStyle')!r} is not a {wanted}")
            elif control.tag == "menu":
                self.in_range(control.get("value"), (1, len(control)), name)
            elif control.tag == "button":
                self.in_range(control.get("value"), (0, len(control) - 1), name)
                if styles.get(control.get("controlStyle")) != "buttonStyle":
                    self.say(f"{name}: no button style {control.get('controlStyle')!r}")

    def shadows(self):
        """The innermost setting wins, so a value set further in cuts the panel off."""
        moved = {(b.get("groupIndex"), b.get("parameter")) for b in self.root.find("ui").iter("binding")}
        for number, group in enumerate(self.root.findall("groups/group")):
            oscillator = group.find("oscillator")
            if oscillator is None:
                self.say(f"group {group.get('name')!r} has no oscillator")
                continue
            if (group.get("waveform") or oscillator.get("waveform")) not in WAVEFORMS:
                self.say(f"group {group.get('name')!r} has no known waveform")
            for name in ("waveform", "wavetablePosition", "polyphony"):
                if (str(number), "OSCILLATOR_" + {"wavetablePosition": "WAVETABLE_POSITION"}.get(name, name.upper())) in moved:
                    if oscillator.get(name) is not None:
                        self.say(f"group {group.get('name')!r}: {name} on the oscillator overrides the panel")
        for group in self.root.findall("groups/group"):
            for name in ("attack", "decay", "sustain", "release", "ampVelTrack"):
                if group.get(name) is not None:
                    self.say(f"group {group.get('name')!r} sets {name}, which cuts it off from the panel")

    def versions(self):
        text = self.path.read_text(encoding="utf-8")
        stated = self.root.get("minVersion", "0")
        for feature, needed in NEEDS.items():
            if feature in text and version(needed) > version(stated):
                self.say(f"{feature} needs player {needed}, but minVersion is {stated}")

    def run(self):
        if self.root is None:
            return self.problems
        self.elements(self.root)
        if not self.problems:  # the rest assumes the structure is sound
            for check in (self.bindings, self.values, self.shadows, self.versions):
                check()
        return self.problems


def check_wavetable(path, frame=2048):
    data = Path(path).read_bytes()
    problems = []
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        return [f"{path.name}: not a WAV file"]
    form, channels, _, _, _, bits = struct.unpack("<HHIIHH", data[20:36])
    if (form, channels, bits) != (1, 1, 16):
        problems.append(f"{path.name}: expected 16-bit mono PCM")
    size = struct.unpack("<I", data[40:44])[0]
    if size % (frame * 2) or size != len(data) - 44:
        problems.append(f"{path.name}: not a whole number of {frame}-sample frames")
    return problems


def check_library(folder):
    folder = Path(folder)
    problems = []
    presets = sorted(folder.glob("*.dspreset"))
    if not presets:
        problems.append("no presets")
    for preset in presets:
        problems += Checker(preset).run()
    for table in sorted((folder / "Wavetables").glob("*.wav")):
        problems += check_wavetable(table)
    info = Checker(folder / "DSLibraryInfo.xml")
    if info.root is not None:
        listed = [node.get("file") for node in info.root.iter("preset")]
        for name in listed + [info.root.get("coverArt")]:
            info.file(name, "DSLibraryInfo.xml")
        if len(set(listed)) != len(listed):
            info.say("a preset is listed twice")
    return problems + info.problems
