#!/usr/bin/env python3
"""Play the nine sounds in the real Decent Sampler and measure what the knobs and pads do.

    python tests/sound.py RIG [--gate 2 3 5] [--sound Cellar ...] [--before FOLDER] [--results FILE]

RIG is a folder with a test rig: `RIG/rig stage/mod_take.py job.json` opens a preset in the
standalone player, plays the MIDI events of each take in real time and records them. MODSYNTH_RIG
can name it instead. FOLDER holds the presets of an earlier version, for gate 5.

Gate 2: every knob changes every sound, over its whole travel.
Gate 3: every pad is heard at full strength, a soft hit does less, and letting go leaves nothing behind.
Gate 5: untouched, every sound is as loud, as bright and as high as in the earlier version.
Gate 6 is a picture of the panel at rest and with a pad held; this script takes it.
"""

import argparse
import atexit
import json
import os
import shutil
import subprocess
import sys
import warnings
from pathlib import Path

import numpy as np
from scipy.io import wavfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import controls as c  # noqa: E402
from patches import PATCHES  # noqa: E402

warnings.filterwarnings("ignore", category=wavfile.WavFileWarning)
RATE = 48000
SOUNDS = [p["name"] for p in PATCHES]
VALUES = {p["name"]: p["values"] for p in PATCHES}
KEY = {"Cellar": 48, "Rubber": 48}  # everything else is played at middle C
STRUCK = {"Pluck"}  # too short to hold: struck twice a second
SLOW = {"Slow Lamp": 2.2, "Tape Room": 1.2}  # seconds until the note stands
TAIL = {"Slow Lamp": 3.0, "Tape Room": 3.0, "Glass Whistle": 2.0, "Sync Lead": 1.5, "Pluck": 1.5}

def lfo_period(name):
    """Seconds after which a sound that moves by itself stands where it stood, or 0."""
    v = VALUES[name]
    if not any(v[tag] for tag in ("lfo-pitch", "lfo-cutoff", "lfo-shape")):
        return 0
    points = [tuple(map(float, pair.split(","))) for pair in c.RATE_CURVE.split(";")]
    return 1 / float(np.interp(v["lfo-rate"], *zip(*points)))


LOUDER = 3.0  # dB, overall or in one band
BRIGHTER = 1.25
STILL = 1.0  # dB that a quarter turn must bring at least
BACK = 1.0, 5.0  # dB and cents after letting go
REST = 0.5, 5.0  # dB and cents against the version before


# --- playing ---------------------------------------------------------------------------------

def knob(number, value):
    return [0xB0, number, value]


def pad(number, value):
    return [0xB9, number, value]


def stored(name, number):
    control = c.BY_TAG[c.MIDI[number]]
    return round((VALUES[name][control.tag] - control.low) / (control.high - control.low) * 127)


def key(start, stop, note, velocity=100):
    return [[start, [0x90, note, velocity]], [stop, [0x80, note, 0]]]


def playing(name, start, stop):
    note = KEY.get(name, 60)
    if name not in STRUCK:
        return key(start, stop, note)
    return [event for i in range(int((stop - start) * 2 + 0.01)) for event in key(start + i / 2, start + i / 2 + 0.4, note)]


def turn(number, start, first, last, seconds=0.15):
    values = np.linspace(first, last, 16).round().astype(int)
    return [[start + seconds * i / 15, knob(number, int(v))] for i, v in enumerate(values)]


class Rig:
    def __init__(self, folder, library, label):
        self.folder, self.label = Path(folder).resolve(), f"{label}_{os.getpid()}"
        self.library = self.folder / "lib" / f"mod_{self.label}"
        shutil.rmtree(self.library, ignore_errors=True)
        shutil.copytree(library, self.library)
        atexit.register(shutil.rmtree, self.library, ignore_errors=True)

    def groups(self, preset, groups):
        """Groups of takes that must stand in one recording, packed into recordings of a minute or so."""
        found, packed, length = {}, {}, 0.0
        for number, (label, takes) in enumerate(groups.items()):
            packed.update({(label, take["name"]): dict(take, name=(label, take["name"])) for take in takes})
            length += sum(max(take["dur"] + take["gap"], lfo_period(preset)) for take in takes)
            if length > 60 or number == len(groups) - 1:
                for (group, name), sound in self.play(preset, list(packed.values())).items():
                    found.setdefault(group, {})[name] = sound
                packed, length = {}, 0.0
        return found

    def play(self, preset, takes, still=True, **more):
        """Record the takes in one go and cut them apart.

        A sound with an LFO is never twice the same. So that two takes can be compared, they start at the
        same point of the LFO, and `still` turns the chorus down, whose own slow wave keeps another time.
        """
        period, clock, events, shots = lfo_period(preset), 0.0, [], []
        if still and VALUES[preset]["chorus"]:
            events.append([0, knob(93, 0)])
            clock = 0.2
        # One note first that nobody listens to: a mono sound would glide into the first take.
        events += [[clock + t, data] for t, data in playing(preset, 0.1, 0.7)]
        clock += 0.8 + TAIL.get(preset, 0.4)
        starts = []
        for take in takes:
            if period:
                clock = np.ceil(clock / period - 1e-9) * period
            starts.append(clock)
            events += [[clock + t, data] for t, data in take["events"]]
            shots += [[clock + t, name] for t, name in take.get("shots", ())]
            clock += take["dur"] + take.get("gap", 0)
        job, out = self.library / "job.json", f"mod_{self.label}"
        whole = dict(name="all", dur=clock + 0.1, events=events, shots=shots)
        job.write_text(json.dumps(dict(preset=f"lib/{self.library.name}/{preset}.dspreset", out=out, takes=[whole], **more)))
        for _ in range(3):
            run = subprocess.run(["flock", str(self.folder / "LOCK"), str(self.folder / "rig"), "stage/mod_take.py",
                                  f"lib/{self.library.name}/job.json"], capture_output=True, text=True)
            if not run.stdout.strip().endswith("ok 1"):
                raise SystemExit(f"{preset}: the rig stopped\n{run.stdout[-400:]}{run.stderr[-800:]}")
            path = self.folder / "out" / out / "all.wav"
            sound = wavfile.read(path)[1].astype(float).T
            if not shots:
                shutil.rmtree(path.parent)
            # The recorder begins a little early and cuts so that the end is right. If it is shorter
            # than the takes, it has lost something, and nothing in it stands where it should.
            late = sound.shape[1] / RATE - whole["dur"]
            if late >= 0:
                break
            print(f"{preset}: the recording lost {-late:.2f} s, once more", file=sys.stderr, flush=True)
        else:
            raise SystemExit(f"{preset}: no whole recording in three tries")
        return {take["name"]: part(sound, start + late, start + late + take["dur"]) for take, start in zip(takes, starts)}


# --- measuring -------------------------------------------------------------------------------

EDGES = np.geomspace(55, 14080, 17)  # half octaves


def part(x, start, stop):
    return x[:, int(start * RATE) : int(stop * RATE)]


def level(x):
    return 10 * np.log10(np.mean(x**2) + 1e-14)


def frames(x, size, step):
    """Power per band, frame by frame, in dB."""
    window = np.hanning(size)
    starts = range(0, x.shape[1] - size + 1, step)
    power = np.array([(np.abs(np.fft.rfft(x[:, s : s + size] * window, axis=1)) ** 2).mean(0) for s in starts])
    pitch = np.fft.rfftfreq(size, 1 / RATE)
    scale = 2 / (window**2).sum() / size
    return 10 * np.log10(np.array([power[:, (pitch >= a) & (pitch < b)].sum(1) for a, b in zip(EDGES, EDGES[1:])]).T * scale + 1e-14)


def bands(x):
    return 10 * np.log10((10 ** (frames(x, 4096, 2048) / 10)).mean(0))


def swing(x, floor):
    """How far each band moves up and down within the take."""
    f = np.maximum(frames(x, 1024, 256), floor)
    return np.percentile(f, 95, axis=0) - np.percentile(f, 5, axis=0)


def brightness(x):
    power = 10 ** (bands(x) / 10)
    return np.exp((power * np.log(np.sqrt(EDGES[1:] * EDGES[:-1]))).sum() / power.sum())


def pitch(x, near):
    """The middle of the lowest partial, in cents from where it is expected."""
    size = 1 << 19
    power = np.abs(np.fft.rfft(x.sum(0) * np.hanning(x.shape[1]), size)) ** 2
    hertz = np.fft.rfftfreq(size, 1 / RATE)
    inside = (hertz > near * 0.94) & (hertz < near * 1.06)
    power, cents = power[inside], 1200 * np.log2(hertz[inside] / near)
    loud = power > power.max() / 100
    return float((power[loud] * cents[loud]).sum() / power[loud].sum())


def difference(a, b):
    """How far take b is from take a, in the units of the gates."""
    one, two = bands(a), bands(b)
    # What lies 30 dB below the loudest band does not count: the ear has that band to listen to.
    floor = max(one.max(), two.max()) - 30
    ratio = brightness(b) / brightness(a)
    return dict(
        level=abs(level(b) - level(a)),
        band=np.abs(np.maximum(two, floor) - np.maximum(one, floor)).max(),
        swing=np.abs(swing(b, floor) - swing(a, floor)).max(),
        bright=max(ratio, 1 / ratio),
    )


def clear(found, idle=None):
    """The limits of gate 2, and never less than twice what two equal takes differ by."""
    floor = idle or dict(level=0, band=0, swing=0, bright=1)
    return bool(any(found[k] >= max(LOUDER, 2 * floor[k]) for k in ("level", "band", "swing"))
                or found["bright"] >= max(BRIGHTER, 1 + 2 * (floor["bright"] - 1)))


def brief(found):
    return f"{found['level']:.1f}/{found['band']:.1f}/{found['swing']:.1f} dB x{found['bright']:.2f}"


def course(x, start, stop):
    return np.array([level(part(x, t, t + 0.03)) for t in np.arange(start, stop - 0.03, 0.01)])


def rise(x, quick, start, stop):
    """Seconds from the key until the sound is within 6 dB of the same note with the quickest attack."""
    first = course(quick, start, stop)
    return 0.01 * int(np.argmax((course(x, start, stop) >= first - 6) & (first > first.max() - 40)))


def fall(x, stop, end):
    """Seconds from letting go of the key until the sound stays 20 dB down."""
    full = level(part(x, stop - 0.1, stop))
    return 0.01 * int(np.flatnonzero(course(x, stop - 0.03, end) >= full - 20)[-1])


# --- gates -----------------------------------------------------------------------------------

STEPS = (0, 32, 64, 96, 127)


def gate2(rig, name, numbers=None):
    """Knob by knob: turned from its left end to each quarter under a sounding note."""
    results = {}
    at = 0.3 + SLOW.get(name, 0.8)
    if name in STRUCK:
        at = 1.25
    window = at + 0.2, at + 1.2
    groups = {}
    hold = 0.12 if name in STRUCK else SLOW.get(name, 0.6)
    for number in numbers or c.KNOBS:
        tag, home = c.MIDI[number], stored(name, number)
        takes, gap = [], TAIL.get(name, 0.4)
        if tag == "amp-attack":
            for v in STEPS:
                length = 6.5 if v in (0, 127) else 0.8 + 6.5 * (v / 127) ** 3
                takes.append(dict(name=f"k{v}", dur=length + 0.5, gap=gap, events=[[0, knob(number, v)], *key(0.3, 0.3 + length, KEY.get(name, 60))]))
        elif tag == "amp-release":
            for v in STEPS:
                takes.append(dict(name=f"k{v}", dur=0.3 + hold + 1.5 + 5 * (v / 127) ** 3, gap=gap + 6 * (v / 127) ** 3,
                                  events=[[0, knob(number, v)], *key(0.3, 0.3 + hold, KEY.get(name, 60))]))
        else:
            for v in ("0", "again", 32, 64, 96, 127):
                turned = [] if isinstance(v, str) else turn(number, at, 0, v)
                takes.append(dict(name=f"k{v}", dur=window[1] + 1.1, gap=gap,
                                  events=[[0, knob(number, 0)], *playing(name, 0.3, window[1]), *turned]))
        takes[-1]["events"].append([takes[-1]["dur"] - 0.02, knob(number, home)])
        groups[number] = takes
    for number, sound in rig.groups(name, groups).items():
        tag = c.MIDI[number]
        label = f"knob {number - 69} {tag}"
        if tag in ("amp-attack", "amp-release"):
            if tag == "amp-attack":
                times = [rise(sound[f"k{v}"], sound["k0"], 0.3, min(sound[f"k{v}"].shape[1] / RATE - 0.2, 6.8)) for v in STEPS]
            else:
                times = [fall(sound[f"k{v}"], 0.3 + hold, sound[f"k{v}"].shape[1] / RATE) for v in STEPS]
            # From the second quarter on each must be slower than the one before, or change the sound where
            # it starts or ends by as much as gate 2 asks. (A room or an echo may hide a short release.)
            begin = 0.35 if tag == "amp-attack" else 0.35 + hold
            near = [part(sound[f"k{v}"], begin, begin + (0.4 if tag == "amp-attack" else 1.0)) for v in STEPS]
            apart = [difference(a, b) for a, b in zip(near, near[1:])]
            good = all(b > a * 1.15 and b > a + 0.02 or clear(d) for a, b, d in zip(times[1:], times[2:], apart[1:]))
            good = good and (times[-1] > times[0] + 0.5 or clear(difference(near[0], near[-1])))
            results[label] = dict(passed=bool(good), 
                                  text=" ".join(f"{t:.2f}" for t in times) + " s | quarter by quarter " + " ".join(map(brief, apart)))
            continue
        cut = {v: part(sound[f"k{v}"], *window) for v in ("0", "again", 32, 64, 96, 127)}
        idle = difference(cut["0"], cut["again"])
        found = [difference(cut["0"], cut[v]) for v in STEPS[1:]]
        step = [difference(a, b) for a, b in zip([cut[v] for v in ("0", 32, 64, 96)], [cut[v] for v in STEPS[1:]])]
        quietest = min(level(cut[v]) for v in cut)
        text = f"idle {brief(idle)} | 32 {brief(found[0])} | 64 {brief(found[1])} | 96 {brief(found[2])} | 127 {brief(found[3])}"
        text += " | quarter by quarter " + " ".join(f"{max(s['level'], s['band'], s['swing']):.1f}" for s in step) + f" | quietest {quietest:.0f} dB"
        good = clear(found[3], idle)
        half = clear(found[1], idle)
        if tag == "reverb-mix":  # a room is heard best when the note ends
            after = {v: part(sound[f"k{v}"], window[1] + 0.4, window[1] + 1.1) for v in cut}
            tails = [level(after[v]) - level(after["0"]) for v in STEPS[1:]]
            text += " | after the key " + " ".join(f"{t:+.1f}" for t in tails) + " dB"
            good, half = good or tails[-1] >= LOUDER, half or tails[1] >= LOUDER
            step = [dict(s, level=max(s["level"], b - a)) for s, a, b in zip(step, [0, *tails], tails)]
        # Not only in the last quarter: the first half is clear by itself, and no quarter stands still.
        even = all(max(s["level"], s["band"], s["swing"]) >= STILL for s in step)
        results[label] = dict(passed=bool(good and half and even and quietest > -90), half=bool(half), even=bool(even), text=text)
    return results


def click(x, moment, reference):
    """How far a burst above 5 kHz at `moment` stands out of what surrounds it, dB."""
    def burst(sound, start, stop):
        size, best = 96, -140
        for s in range(int(start * RATE), int(stop * RATE) - size, 48):
            power = (np.abs(np.fft.rfft(sound[:, s : s + size] * np.hanning(size), axis=1)) ** 2).mean(0)
            best = max(best, 10 * np.log10(power[10:].sum() + 1e-12))
        return best
    around = max(burst(x, moment - 0.3, moment - 0.03), burst(x, moment + 0.12, moment + 0.4),
                 burst(reference, moment - 0.03, moment + 0.1))
    return burst(x, moment - 0.03, moment + 0.1) - around


def near(name):
    """The pitch of the lowest oscillator that is up, for the note that is played."""
    v = VALUES[name]
    return min(v[f"osc{i}-tune"] for i in (1, 2, 3) if v[f"osc{i}-level"])


def gate3(rig, name, numbers=None, neighbours=True):
    results = {}
    down = 0.3 + (SLOW.get(name) or 0.7)
    if name in STRUCK:
        down = 1.25
    up = down + 1.0
    end = up + 2.6
    gap = TAIL.get(name, 0.4)
    hertz = 440 * 2 ** ((KEY.get(name, 60) - 69 + near(name)) / 12)

    def held(label, moves, first=()):
        return dict(name=label, dur=end + 0.1, gap=gap, events=[*first, *playing(name, 0.3, end), *moves])

    def through(label, moves):
        # Down through the end of the note, up in silence, then the same note once more.
        return dict(name=label, dur=up + 3.4, gap=gap, events=[*playing(name, 0.3, down + 0.5), *moves, *playing(name, up + 0.7, up + 3.2)])

    numbers = list(numbers or c.PADS)
    over = max(2.0, lfo_period(name)) if lfo_period(name) < 3 else 2.0  # a whole turn of the LFO if it is quick
    during, after, later = (down + 0.1, up), (up + 0.25, up + 0.25 + over), (up + 0.8, up + 0.7 + over)
    groups = {}
    for start in range(0, len(numbers), 3):
        # Every three pads bring takes without a pad, in the same recording.
        takes = [held("ref1", []), held("ref2", []), through("end1", [])]
        for n in numbers[start : start + 3]:
            for v in (40, 127):
                takes.append(held(f"p{n}v{v}", [[down, pad(n, v)], [up, pad(n, 0)]]))
            takes.append(through(f"e{n}", [[down, pad(n, 127)], [up, pad(n, 0)]]))
        groups[start] = takes
    played = rig.groups(name, groups)
    for place, n in enumerate(numbers):
        sound = played[place // 3 * 3]
        ref = part(sound["ref1"], *during)
        idle = difference(ref, part(sound["ref2"], *during))
        soft, hard = (part(sound[f"p{n}v{v}"], *during) for v in (40, 127))
        full, light, apart = difference(ref, hard), difference(ref, soft), difference(soft, hard)
        shift = level(part(sound[f"p{n}v127"], *after)) - level(part(sound["ref1"], *after))
        cents = pitch(part(sound[f"p{n}v127"], *after), hertz) - pitch(part(sound["ref1"], *after), hertz)
        still = level(part(sound["ref2"], *after)) - level(part(sound["ref1"], *after))
        still2 = pitch(part(sound["ref2"], *after), hertz) - pitch(part(sound["ref1"], *after), hertz)
        shift2 = level(part(sound[f"e{n}"], *later)) - level(part(sound["end1"], *later))
        cents2 = pitch(part(sound[f"e{n}"], *later), hertz) - pitch(part(sound["end1"], *later), hertz)
        clicks = [click(sound[f"p{n}v127"], t, sound["ref1"]) for t in (down, up)]
        checks = dict(
            heard=clear(full, idle),
            softer=max(apart["level"], apart["band"], apart["swing"]) >= 1.5 or apart["bright"] >= 1.12,
            back=abs(shift) <= BACK[0] and abs(cents) <= BACK[1] and abs(shift2) <= BACK[0] and abs(cents2) <= BACK[1],
            click=max(clicks) < 12 or n in (16, 18),
            sounds=level(hard) > level(ref) - 20,
        )
        results[f"pad {n} {c.PADS[n].name}"] = dict(
            passed=all(checks.values()), failed=[k for k, v in checks.items() if not v],
            text=f"full {brief(full)} | soft {brief(light)} | apart {brief(apart)} | idle {brief(idle)} | "
                 f"back {shift:+.2f} dB {cents:+.1f} ct (without a pad {still:+.2f} dB {still2:+.1f} ct), next note {shift2:+.2f} dB {cents2:+.1f} ct | "
                 f"click {clicks[0]:.0f} {clicks[1]:.0f} dB")
    if neighbours:
        results.update(beside(rig, name, numbers, down, gap))
    return results


BESIDE = {70: ((20, 17, 22, 23), (32, 64, 96, 127)), 73: ((17, 22), (64, 127)), 71: ((21,), (64, 127))}


def beside(rig, name, numbers, down, gap):
    """The pads again while the knob that works on the same thing is turned up."""
    results = {}
    stop = down + 1.0
    groups = {}
    for number, (pads, places) in BESIDE.items():
        pads = [n for n in pads if n in numbers]
        for place in places if pads else ():
            def take(label, moves):
                back = [[stop + 0.07, knob(number, stored(name, number))]]
                return dict(name=label, dur=stop + 0.1, gap=gap, events=[[0, knob(number, place)], *playing(name, 0.3, stop), *moves, *back])
            groups[number, place] = [take("ref1", []), take("ref2", [])] + [take(n, [[down, pad(n, 127)], [stop + 0.05, pad(n, 0)]]) for n in pads]
    for (number, place), sound in rig.groups(name, groups).items():
        cut = {k: part(x, down + 0.1, stop) for k, x in sound.items()}
        idle = difference(cut["ref1"], cut["ref2"])
        for n in [k for k in cut if not isinstance(k, str)]:
            full = difference(cut["ref1"], cut[n])
            loud = level(cut[n]) - level(cut["ref1"])
            results[f"pad {n} {c.PADS[n].name}, knob {number - 69} at {place}"] = dict(
                passed=bool(clear(full, idle) and -20 < loud < 12),
                text=f"{brief(full)} | idle {brief(idle)} | level {loud:+.1f} dB")
    return results


def gate5(rig, name, before):
    """Twice the old version, twice the new one, each opened afresh."""
    root = KEY.get(name, 60)
    start = SLOW.get(name, 0.2)
    period = lfo_period(name)
    long = 2.2 if name in STRUCK else start + max(2.2, period * np.ceil(2.2 / period) if period else 0)
    takes = [dict(name=f"n{n}", dur=0.3 + long, gap=TAIL.get(name, 0.4) + 1, events=playing(name, 0.3, 0.3 + long)) for n in (0, 1, 2)]
    for take, step in zip(takes, (-12, 0, 12)):
        take["events"] = [[t, [b[0], b[1] + step, b[2]]] for t, b in take["events"]]
    old = [before.play(name, takes, still=False) for _ in range(2)]
    new = [rig.play(name, takes, still=False) for _ in range(2)]
    text, good = [], True
    for n, step in enumerate((-12, 0, 12)):
        hertz = 440 * 2 ** ((root + step - 69 + near(name)) / 12)
        cut = lambda takes: part(takes[f"n{n}"], 0.3 + (0 if name in STRUCK else start), 0.3 + long)
        o, w = [cut(t) for t in old], [cut(t) for t in new]
        shift = np.mean([level(x) for x in w]) - np.mean([level(x) for x in o])
        cents = np.mean([pitch(x, hertz) for x in w]) - np.mean([pitch(x, hertz) for x in o])
        found, idle = difference(o[0], w[0]), difference(o[0], o[1])
        good &= abs(shift) <= REST[0] and abs(cents) <= REST[1]
        text.append(f"{step:+d}: {shift:+.2f} dB {cents:+.1f} ct, bands {found['band']:.1f} dB x{found['bright']:.2f} (old twice {level(o[1]) - level(o[0]):+.2f} dB, {idle['band']:.1f} dB)")
    return {"at rest": dict(passed=bool(good), text=" | ".join(text))}


def pictures(rig, name):
    """Gate 6: the panel at rest, and with one knob turned and one pad held."""
    rig.play(name, [
        dict(name="rest", dur=1.0, events=[], shots=[[0.3, f"{name}-rest"]]),
        dict(name="held", dur=1.6, shots=[[1.0, f"{name}-held"]],
             events=[*turn(70, 0, stored(name, 70), 100), *key(0.2, 1.4, 60), [0.4, pad(17, 90)], [0.45, pad(20, 127)],
                     [1.4, pad(17, 0)], [1.4, pad(20, 0)]]),
        dict(name="after", dur=1.0, events=[], shots=[[0.3, f"{name}-after"]]),
    ], screen="1700x1200")
    print(f"gate 6 | {name} | pictures in {rig.folder / 'out' / ('mod_' + rig.label)}")


def main():
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("rig", nargs="?", default=os.environ.get("MODSYNTH_RIG"))
    options.add_argument("--gate", type=int, nargs="+", default=[2, 3, 5, 6], choices=(2, 3, 5, 6))
    options.add_argument("--sound", nargs="+", default=SOUNDS, choices=SOUNDS)
    options.add_argument("--cc", type=int, nargs="+", help="only these knobs or pads, by controller number")
    options.add_argument("--before", help="presets of the earlier version, for gate 5")
    options.add_argument("--results", type=Path, help="JSON file; results already in it are kept")
    chosen = options.parse_args()
    if not chosen.rig:
        options.error("where is the rig?")
    rig = Rig(chosen.rig, ROOT / "modSynth", "gates")
    before = Rig(chosen.rig, chosen.before, "before") if chosen.before else None
    results = json.loads(chosen.results.read_text()) if chosen.results and chosen.results.exists() else {}
    failed = 0
    for gate in chosen.gate:
        for name in chosen.sound:
            if gate == 6:
                pictures(rig, name)
                continue
            if gate == 5 and not before:
                print("gate 5 needs --before")
                break
            if gate == 2:
                found = gate2(rig, name, [n for n in chosen.cc or c.KNOBS if n in c.KNOBS])
            elif gate == 3:
                found = gate3(rig, name, [n for n in chosen.cc or c.PADS if n in c.PADS])
            else:
                found = gate5(rig, name, before)
            results.setdefault(str(gate), {}).setdefault(name, {}).update(found)
            for label, result in found.items():
                failed += not result["passed"]
                note = "" if result["passed"] else " " + " ".join(result.get("failed", []))
                half = " (first half too weak)" if result.get("half") is False else ""
                half += " (a quarter stands still)" if result.get("even") is False else ""
                print(f"gate {gate} | {name} | {label} | {'passed' if result['passed'] else 'NOT PASSED'}{note}{half} | {result['text']}", flush=True)
            if chosen.results:
                chosen.results.write_text(json.dumps(results, indent=1))
    return failed > 0


if __name__ == "__main__":
    sys.exit(main())
