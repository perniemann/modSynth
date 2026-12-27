# modSynth

A subtractive synth for [Decent Sampler](https://www.decentsamples.com/), the free sample player. Version 2 contains no recordings: three oscillators, a filter on every note, two envelopes, an LFO and four effects, on a panel painted by a script.

![The modSynth panel: oscillators, mixer, filter and effects on top; voice, LFO, two envelopes and a scope below](docs/panel.png)

*Drawn from the preset file by the build script. This is not a screenshot; the player sets the menus in its own font.*

> **State of testing.** Every element, parameter and range is checked against the Decent Sampler 1.49.0 guide. How far several modulations add up is not checked, and nobody has played it in Decent Sampler yet. What to listen for is in [docs/listening.md](docs/listening.md).

## Install

You need Decent Sampler 1.43.0 or newer.

1. Get the library. Packaged versions are under [Releases](../../releases). If 2.0.0 is not there yet, download this repository as a ZIP; the `modSynth` folder inside is the complete library.
2. Open `modSynth-2.0.0.dslibrary`, or `modSynth 2.dspreset` from the folder, in Decent Sampler.

Version 2 has its own library and preset names, so version 1 can stay installed, and projects made with version 1 need it. Do not unpack version 2 over an old `modSynth` folder.

## How the sound travels

Oscillators, mixer, filter, amp envelope, drive, chorus, delay, reverb. The top row of the panel is that path; the bottom row is everything that moves it. A red cap sets how far one thing moves another.

| Section | What it does |
|---|---|
| **Osc 1, Osc 2** | Saw, square, triangle or sine. Tune covers two octaves either way in semitones; Fine, on Osc 2 and 3, half a semitone. |
| **Osc 3** | Scans a wavetable. *Pulse* narrows from 50 % to 10 %. *Sync* is a hard-synced saw whose slave climbs from the root to two octaves above it. Shape picks the spot; the filter envelope and the LFO can move it. |
| **Filter** | Two-pole low-pass, or four poles with Slope at 24 dB. Each note has its own. |
| **Voice** | Poly has eight voices. Mono restarts the envelopes on every new key; Legato slides without restarting. Both fall back to a key still held. |
| **LFO** | One wave and rate, three depths: pitch, cutoff and shape. The mod wheel has its own vibrato at 5 Hz. |
| **Effects** | A mix knob at zero is off. Drive has a switch, because the guide does not promise that its lowest setting is clean. |

Tune takes effect on the next note, not on one already sounding.

MIDI controllers: 1 vibrato, 5 glide, 70 shape, 71 resonance, 72 amp release, 73 amp attack, 74 cutoff, 75 amp decay, 76 LFO rate, 91 reverb, 93 chorus.

## Sounds

| | |
|---|---|
| **Bass** | *Cellar*: saw and square an octave down, filter kept low. *Rubber*: triangle with a short resonant snap. |
| **Lead** | *Sync Lead*: the envelope drags the sync ratio down on every note. *Glass Whistle*: a sine with breath and slow slides. |
| **Keys** | *Pulse Keys*: slow pulse drift under a square. *Pluck*: the filter falls in a fifth of a second. |
| **Pad** | *Slow Lamp*: more than a second to open. *Tape Room*: drifting pitch and dark repeats. |

`modSynth 2` is the plain starting point.

## Limits

- Sync is a computed wavetable of the effect, not two oscillators resetting each other. The wavetables stop at 48 partials, so low notes on Osc 3 are darker than on the other two. If the player does not filter them, notes above A4 alias, faintly up to C5 and plainly from C6.
- The guide lists wavetable position as fixed in one place and shows an LFO moving it in another. If the player follows the first, Shape still works by hand, and the envelope and LFO do nothing to it.
- Delay and LFO run in seconds and hertz, not in time with the host.
- Every note runs all four sources and their filters, even those turned down. The load on the processor is unmeasured.
- The filter does not follow the keyboard and does not self-oscillate. Decent Sampler documents neither.

## Build it

```bash
pip install -r requirements.txt -r requirements-dev.txt
python build.py            # writes modSynth/ and docs/panel.png, then checks them
python -m pytest
python build.py --package  # dist/modSynth-2.0.0.dslibrary
```

| File | Holds |
|---|---|
| `tools/controls.py` | Every control: position, label, range and what it moves. Start here. |
| `tools/patches.py` | The nine sounds, mostly in hertz, seconds and semitones |
| `tools/instrument.py` | Writes the presets |
| `tools/wavetables.py` | Computes the two wavetables |
| `tools/panel.py` | Paints the panel and knobs, all lit by one lamp |
| `tools/preview.py` | Draws a preset's interface from its XML |
| `tools/validate.py` | Compares the result with the guide |

Decent Sampler skips names it does not know without a word. Version 1 shipped three effect knobs that did nothing, so here an unknown name fails the build. So do two controls writing to one parameter, a label too faint to read, and a committed library that differs from its source.

## Licence

[MIT](LICENSE). The panel lettering is [Routed Gothic](https://github.com/dse/routed-gothic) by Darren Embry, under the [SIL Open Font License](tools/fonts/OFL.md).
