# modSynth

A subtractive synth for [Decent Sampler](https://www.decentsamples.com/), the free player for Windows, macOS, Linux and iOS. Three oscillators, a filter on every note, two envelopes, an LFO and four effects. No samples; every sound is generated as you play.

![The modSynth panel: oscillators, mixer, filter and effects on top; voice, LFO, two envelopes and a scope below](docs/panel.png)

## Install

1. Install [Decent Sampler](https://www.decentsamples.com/) 1.43 or newer.
2. Download the `.dslibrary` file of version 2 from [Releases](../../releases).
3. Open it in Decent Sampler and pick a sound from the preset menu.

Version 2 is a separate library. Keep version 1 installed if you have projects that use it.

## Playing it

The top row is the path the sound takes, from oscillators to effects. The bottom row is everything that moves it. A red cap sets how far one thing moves another.

| Section | What it does |
|---|---|
| **Osc 1, Osc 2** | Saw, square, triangle or sine. Tune covers two octaves either way, Fine (Osc 2 and 3) half a semitone. |
| **Osc 3** | *Pulse* narrows from a square to a 10 % sliver. *Sync* tears a hard-synced saw up through two octaves. Shape sweeps either by hand, by envelope or by LFO. |
| **Filter** | Low-pass at 12 or 24 dB, with its own envelope. |
| **Voice** | Poly plays eight notes. Mono restarts the envelopes on every new key; Legato slides without restarting. |
| **LFO** | One wave and rate for pitch, cutoff and shape. The mod wheel adds a 5 Hz vibrato. |
| **Effects** | Drive, chorus, delay and reverb. |

Tune changes the next note, not the one already sounding.

### Sounds

| | |
|---|---|
| **Bass** | *Cellar*: saw and square an octave down, filter kept low. *Rubber*: triangle with a short resonant snap. |
| **Lead** | *Sync Lead*: the envelope drags the sync down on every note. *Glass Whistle*: a sine with breath and slow slides. |
| **Keys** | *Pulse Keys*: slow pulse drift under a square. *Pluck*: the filter falls in a fifth of a second. |
| **Pad** | *Slow Lamp*: more than a second to open. *Tape Room*: drifting pitch and dark repeats. |

`modSynth 2` is the plain starting point for your own.

### MIDI

| CC | Control | CC | Control |
|---|---|---|---|
| 1 | Vibrato | 74 | Cutoff |
| 5 | Glide | 75 | Amp decay |
| 70 | Shape | 76 | LFO rate |
| 71 | Resonance | 91 | Reverb |
| 72 | Amp release | 93 | Chorus |
| 73 | Amp attack | | |

### Good to know

Sync is a computed wavetable, not two oscillators resetting each other. Osc 3 is darker than the other two in the lowest octaves. Delay and LFO run free of the host tempo, and the filter does not follow the keyboard.

## Changing it

The synth and its panel are written by a few Python scripts. [docs/building.md](docs/building.md) explains how to move a knob, add a sound or repaint the panel.

## Licence

[MIT](LICENSE). The panel lettering is [Routed Gothic](https://github.com/dse/routed-gothic) by Darren Embry, under the [SIL Open Font License](tools/fonts/OFL.md).
