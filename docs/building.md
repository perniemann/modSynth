# Building modSynth

```bash
pip install -r requirements.txt -r requirements-dev.txt
python build.py            # writes modSynth/ and docs/panel.png, then checks them
python -m pytest
python build.py --package  # writes the .dslibrary to dist/
```

The `modSynth` folder is generated and committed. Edit the scripts, not the folder.

| File | Holds |
|---|---|
| `tools/controls.py` | Every control: position, label, range and what it moves. Also the knobs and pads of the device, and the version number. Start here. |
| `tools/patches.py` | The nine sounds, mostly in hertz, seconds and semitones |
| `tools/instrument.py` | Writes the presets |
| `tools/wavetables.py` | Computes the two wavetables |
| `tools/panel.py` | Paints the panel and knobs, all lit by one lamp |
| `tools/preview.py` | Draws a preset's interface from its XML, for `docs/panel.png` |
| `tools/validate.py` | Compares the result with the Decent Sampler 1.49.0 guide |

## What fails the build

Decent Sampler skips names it does not know without a word, so a typo becomes a dead knob. Here it becomes an error. So do two controls writing to one parameter, a MIDI number with two meanings, a label too faint to read, a control under the player's keyboard, and a committed library that differs from its source. How far several modulations add up is not checked.

The guide contradicts itself on one point: it lists wavetable position as fixed, then shows an LFO moving it. The envelope and LFO depths for Shape rely on the second.

## Pads

A pad sends how hard it is hit, and 0 when it is let go. `PADS` in `controls.py` lists the eight. A pad never writes to a panel control: letting go would drag that control to its lowest. It has two ways to push the sound:

- `direct`: the pad writes to a parameter that nothing else sets, and 0 changes nothing there. Osc 1 up works like this.
- `modulator`: the pad moves the depth of a modulator of its own. At depth 0 an envelope rests at the low end of its range and an LFO in the middle, so an LFO's range lies evenly round the neutral value.

`push` in `patches.py` says how far a pad reaches in one sound, and `without` leaves a pad out. `PAD_ROWS` says which pads lie in which row.

## Testing the sound

`tests/sound.py` plays the nine sounds in the real player and measures every knob and pad. It needs a test rig: a folder with a program `rig` that takes `stage/mod_take.py` and a job file, opens the preset in Decent Sampler, plays the MIDI events and records them. The head of the script describes the job.

```bash
python tests/sound.py path/to/rig --before path/to/older/presets --results gates.json
```

## Releasing

1. Play through [listening.md](listening.md).
2. Date the entry in `CHANGELOG.md`.
3. Push a tag such as `v2.2.0`. GitHub builds the library again and publishes it with the changelog entry.
