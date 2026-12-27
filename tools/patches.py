"""The factory sounds.

Values are written in musical units (Hz, seconds, semitones) and turned into
knob positions here, so a patch reads like a patch sheet. Anything a patch
leaves out takes the default in the signature below.

`volume` evens out the loudness between patches. The figures come from an offline
estimate of the signal chain; the ear has the last word.
"""

import controls as c

WAVES = ("Saw", "Square", "Triangle", "Sine")
MODES = ("Poly", "Mono", "Legato")


def patch(
    name, folder, note, volume,
    osc1=("Saw", 0, 0.6), osc2=("Saw", 0, 6, 0.45), osc3=("Pulse", 0.2, 0, 0, 0), noise=0,
    cutoff=1200, resonance=0.12, slope=24, env=0.55, env_shape=0,
    filter_env=(0.005, 0.5, 0.35, 0.3), amp_env=(0.005, 0.5, 0.75, 0.3),
    lfo=(5, 0, 0, 0), mode="Poly", glide=0.05, velocity=0.4,
    drive=None, chorus=0, delay=(0.35, 0.4, 0), reverb=(0.6, 0), damping=0.45,
):
    seconds = lambda t: c.inverse(c.TIME_CURVE, max(t, 0.001))
    values = {
        "osc1-wave": WAVES.index(osc1[0]) + 1, "osc1-tune": osc1[1], "osc1-level": osc1[2],
        "osc2-wave": WAVES.index(osc2[0]) + 1, "osc2-tune": osc2[1], "osc2-fine": osc2[2], "osc2-level": osc2[3],
        "osc3-table": 1 if osc3[0] == "Pulse" else 2, "osc3-shape": osc3[1], "osc3-tune": osc3[2],
        "osc3-fine": osc3[3], "osc3-level": osc3[4], "noise-level": noise,
        "cutoff": round(c.cutoff_position(cutoff), 3), "resonance": resonance,
        "slope": 0 if slope == 24 else 1, "env-cutoff": env, "env-shape": env_shape,
        "lfo-wave": 1, "lfo-rate": c.inverse(c.RATE_CURVE, lfo[0]), "lfo-pitch": lfo[1], "lfo-cutoff": lfo[2], "lfo-shape": lfo[3],
        "mode": MODES.index(mode) + 1, "glide": c.inverse(c.GLIDE_CURVE, glide), "velocity": velocity,
        "drive-on": 0 if drive is None else 1, "drive": 0.3 if drive is None else drive, "chorus": chorus,
        "delay-time": c.inverse(c.DELAY_CURVE, delay[0]), "delay-feedback": delay[1], "delay-mix": delay[2],
        "reverb-size": reverb[0], "reverb-mix": reverb[1], "reverb-damping": damping,
        "filter-sustain": filter_env[2], "amp-sustain": amp_env[2],
    }
    for which, env_times in (("filter", filter_env), ("amp", amp_env)):
        for stage, index in (("attack", 0), ("decay", 1), ("release", 3)):
            values[f"{which}-{stage}"] = seconds(env_times[index])
    return {"name": name, "folder": folder, "note": note, "volume": volume, "values": values}


PATCHES = [
    patch("modSynth 2", None, "Starting point: two saws, one filter, no effects", 0.19),
    patch("Cellar", "Bass", "Saw and square an octave down, filter nearly shut", 0.44,
          osc1=("Saw", -12, 0.75), osc2=("Square", -12, -7, 0.45), osc3=("Pulse", 0.2, 0, 0, 0.15),
          cutoff=180, resonance=0.15, env=0.52, filter_env=(0.003, 0.35, 0.25, 0.2), amp_env=(0.003, 0.4, 0.8, 0.15),
          mode="Mono", glide=0.03, velocity=0.3, drive=0.2),
    patch("Rubber", "Bass", "Triangle body with a short resonant snap", 0.44,
          osc1=("Triangle", -12, 0.9), osc2=("Saw", -12, 4, 0.35),
          cutoff=260, resonance=0.5, env=0.62, filter_env=(0.002, 0.16, 0.05, 0.1), amp_env=(0.002, 0.3, 0.6, 0.12),
          mode="Legato", glide=0.08, velocity=0.5),
    patch("Sync Lead", "Lead", "The envelope drags the sync ratio down on every note", 0.23,
          osc1=("Saw", 0, 0.35), osc2=("Saw", 0, 6, 0), osc3=("Sync", 0.3, 0, 0, 0.8),
          cutoff=6000, resonance=0.06, slope=12, env=0.3, env_shape=0.5,
          filter_env=(0.005, 0.6, 0.3, 0.3), amp_env=(0.003, 0.3, 0.85, 0.15), lfo=(5.5, 0, 0, 0),
          mode="Mono", glide=0.06, velocity=0.3, drive=0.3, delay=(0.32, 0.35, 0.18), reverb=(0.5, 0.1)),
    patch("Glass Whistle", "Lead", "Sine an octave up, breath from the noise, slow slides", 0.23,
          osc1=("Sine", 12, 0.8), osc2=("Sine", 24, 3, 0.15), noise=0.12,
          cutoff=4500, resonance=0.04, slope=12, env=0.3, filter_env=(0.05, 0.3, 0.5, 0.3),
          amp_env=(0.06, 0.2, 0.9, 0.25), lfo=(5.2, 0.45, 0, 0), mode="Legato", glide=0.09, velocity=0.3,
          delay=(0.42, 0.4, 0.22), reverb=(0.75, 0.25)),
    patch("Pulse Keys", "Keys", "Slow pulse width drift under a plain square", 0.23,
          osc1=("Square", 0, 0.4), osc2=("Saw", 0, 5, 0.3), osc3=("Pulse", 0.35, 0, -5, 0.5),
          cutoff=1400, resonance=0.08, slope=12, env=0.55, filter_env=(0.002, 0.7, 0.2, 0.35),
          amp_env=(0.002, 1.2, 0.45, 0.35), lfo=(0.6, 0, 0, 0.25), velocity=0.6, chorus=0.5, reverb=(0.45, 0.15)),
    patch("Pluck", "Keys", "Filter snaps shut in a fifth of a second", 0.42,
          osc1=("Saw", 0, 0.6), osc2=("Square", 12, 3, 0.25), osc3=("Pulse", 0.6, 0, 0, 0.2), noise=0.1,
          cutoff=350, resonance=0.3, env=0.72, filter_env=(0.001, 0.22, 0, 0.2), amp_env=(0.001, 0.45, 0, 0.3),
          velocity=0.7, delay=(0.28, 0.4, 0.25), reverb=(0.5, 0.2)),
    patch("Slow Lamp", "Pad", "Two seconds to open, two and a half to close", 0.22,
          osc1=("Saw", 0, 0.45), osc2=("Saw", 0, 10, 0.45), osc3=("Pulse", 0.3, -12, -4, 0.3),
          cutoff=700, resonance=0.08, env=0.5, filter_env=(1.8, 2.5, 0.6, 2.5), amp_env=(1.2, 1.5, 0.85, 2.5),
          lfo=(0.15, 0, 0.55, 0.15), velocity=0.2, chorus=0.7, reverb=(0.85, 0.45)),
    patch("Tape Room", "Pad", "Drifting pitch, dark repeats", 0.19,
          osc1=("Triangle", 0, 0.6), osc2=("Square", -12, 9, 0.25), osc3=("Sync", 0.2, 12, -4, 0.12), noise=0.06,
          cutoff=1100, resonance=0.06, slope=12, env=0.45, filter_env=(0.8, 2, 0.5, 1.5), amp_env=(0.5, 1, 0.8, 1.8),
          lfo=(0.45, 0.4, 0.5, 0), velocity=0.25, chorus=0.5, delay=(0.55, 0.55, 0.3), reverb=(0.7, 0.35)),
]
