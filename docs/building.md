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
| `tools/controls.py` | Every control: position, label, range and what it moves. Start here. |
| `tools/patches.py` | The nine sounds, mostly in hertz, seconds and semitones |
| `tools/instrument.py` | Writes the presets; holds the version number |
| `tools/wavetables.py` | Computes the two wavetables |
| `tools/panel.py` | Paints the panel and knobs, all lit by one lamp |
| `tools/preview.py` | Draws a preset's interface from its XML, for `docs/panel.png` |
| `tools/validate.py` | Compares the result with the Decent Sampler 1.49.0 guide |

## What fails the build

Decent Sampler skips names it does not know without a word, so a typo becomes a dead knob. Here it becomes an error. So do two controls writing to one parameter, a label too faint to read, a control under the player's keyboard, and a committed library that differs from its source. How far several modulations add up is not checked.

The guide contradicts itself on one point: it lists wavetable position as fixed, then shows an LFO moving it. The envelope and LFO depths for Shape rely on the second.

## Releasing

1. Play through [listening.md](listening.md).
2. Date the entry in `CHANGELOG.md`.
3. Push a tag such as `v2.0.0`. GitHub builds the library again and publishes it with the changelog entry.
