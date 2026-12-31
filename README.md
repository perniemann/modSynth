# modSynth

A subtractive synth for [Decent Sampler](https://www.decentsamples.com/), the free player for Windows, macOS, Linux and iOS. Three oscillators, a filter on every note, two envelopes, an LFO and four effects. No samples; every sound is generated as you play. Version 2.2.0.

![The modSynth panel: oscillators, mixer, filter and effects on top; voice, LFO, two envelopes, a scope and the pads below](docs/panel.png)

## Install

1. Install [Decent Sampler](https://www.decentsamples.com/) 1.43 or newer.
2. Download `modSynth-2.2.0.dslibrary` from [Releases](../../releases).
3. Open the file in Decent Sampler.

Version 2 is a separate library. Keep version 1 installed if you have projects that use it.

## How to use

1. Pick a sound from the preset menu and play.
2. Turn **Cutoff** first: it makes the sound darker or brighter. **Resonance** gives it an edge.
3. The faders shape each note. In **Amp envelope**, *Attack* is how slowly it starts and *Release* how long it rings.
4. Turn up **Delay mix** or **Reverb mix** for space.

With the mouse, drag a knob up or down. Rest the pointer on a knob to read what it does. To get a sound back as it was, pick it again from the preset menu.

### With an Akai MPK mini mk3

Made for the MPK mini mk3 with its factory program 1 (hold **PROG SELECT** and press pad 1). Any controller that sends these CC numbers works.

Turn a knob to set the sound. The panel follows, and a ring with the number stands beside each control:

| Knob | Sets | CC |
|---|---|---|
| 1 | Filter cutoff | 70 |
| 2 | Filter resonance | 71 |
| 3 | Envelope to cutoff | 72 |
| 4 | Wobble | 73 |
| 5 | Amp attack | 74 |
| 6 | Amp release | 75 |
| 7 | Drive | 76 |
| 8 | Reverb mix | 77 |

Hold a pad to push the sound. A harder hit pushes further, and letting go brings the sound back. Press **CC** so that it lights, with **Bank A** chosen; press it again and the pads play notes.

| Pad | While it is held | CC |
|---|---|---|
| | *Upper row* | |
| Cutoff | Opens the filter | 20 |
| Reso | Gives the filter an edge | 21 |
| Growl | Shakes the filter, 25 times a second | 22 |
| Noise | Adds noise | 23 |
| | *Lower row* | |
| Osc 1 up | Bends oscillator 1 up, to an octave | 16 |
| Wobble | Swings the filter, five times a second | 17 |
| Osc 2+3 | Bends oscillators 2 and 3 up, to an octave | 18 |
| Osc 3 in | Brings in oscillator 3 | 19 |

The eight cells at the bottom right of the panel are the pads. A bar fills while a pad is held. A blank cell means that the sound gives that pad nothing to work on.

The joystick pushed up, or a mod wheel (CC 1), adds vibrato. Sideways it bends the pitch. Glide is CC 5, chorus 93, and reverb also 91.

## The panel

The top row is the path the sound takes, from oscillators to effects. The bottom row is everything that moves it. A red cap sets how far one thing moves another.

| Section | What it does |
|---|---|
| **Osc 1, Osc 2** | Saw, square, triangle or sine. Tune covers two octaves either way, Fine (Osc 2 and 3) half a semitone. |
| **Osc 3** | *Pulse* narrows from a square to a 10 % sliver. *Sync* tears a hard-synced saw up through two octaves. Shape sweeps either by hand, by envelope or by LFO. |
| **Filter** | Low-pass at 12 or 24 dB, with its own envelope. |
| **Voice** | Poly plays eight notes. Mono restarts the envelopes on every new key; Legato slides without restarting. |
| **LFO** | One wave and rate for pitch, cutoff and shape. |
| **Effects** | Drive, clean at its left end; Wobble, which swings the filter; chorus, delay and reverb. |

## Sounds

| | |
|---|---|
| **Bass** | *Cellar*: saw and square an octave down, filter kept low. *Rubber*: triangle with a short resonant snap. |
| **Lead** | *Sync Lead*: the envelope drags the sync down on every note. *Glass Whistle*: a sine with breath and slow slides. |
| **Keys** | *Pulse Keys*: slow pulse drift under a square. *Pluck*: the filter falls in a fifth of a second. |
| **Pad** | *Slow Lamp*: more than a second to open. *Tape Room*: drifting pitch and dark repeats. |

`modSynth 2` is the plain starting point for your own.

## Good to know

Sync is a computed wavetable, not two oscillators resetting each other. Osc 3 is darker than the other two in the lowest octaves. Tune changes the next note, not the one already sounding. Delay and LFO run free of the host tempo, and the filter does not follow the keyboard.

## Changing it

The synth and its panel are written by a few Python scripts. [docs/building.md](docs/building.md) explains how to move a knob, add a sound or repaint the panel.

## Licence

[MIT](LICENSE). The panel lettering is [Routed Gothic](https://github.com/dse/routed-gothic) by Darren Embry, under the [SIL Open Font License](tools/fonts/OFL.md).
