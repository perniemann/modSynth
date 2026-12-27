"""Compute the two wavetables that oscillator 3 scans.

pulse.wav  a pulse wave, from a 50 % square down to a 10 % sliver, 64 frames
sync.wav   a hard-synced sawtooth, slave pitch from 1x to 4x the master, 256 frames

Every frame is one cycle of 2048 samples, 16-bit mono. Frames are built from
sine partials, so no edge is drawn naively. The guide does not say whether the
player filters a table for high notes, so assume it does not. Partials are full
up to 12 and fade to nothing at 48. Read without a filter, that keeps folded
partials 50 dB down up to C5, at the price of a darker bottom octave.
"""

import struct
from pathlib import Path

import numpy as np

FRAME = 2048
PARTIALS = 48
FULL = 12
SAMPLE_RATE = 44100
LEVEL = 0.30  # RMS of every frame, so scanning a table does not change the loudness


def partials():
    n = np.arange(1, PARTIALS + 1)
    fade = 0.5 + 0.5 * np.cos(np.pi * np.clip((n - FULL) / (PARTIALS - FULL), 0, 1))
    return n, fade


def level(frame):
    frame = frame - frame.mean()
    return frame * LEVEL / np.sqrt(np.mean(frame**2))


def pulse_frame(width):
    n, fade = partials()
    phase = 2 * np.pi * np.arange(FRAME) / FRAME
    return level((np.sin(np.pi * n * width) / n * fade) @ np.cos(np.outer(n, phase)))


def sync_frame(ratio, oversample=32):
    # Draw the slave far above the target rate, then keep only the partials we want.
    x = (np.arange(FRAME * oversample) + 0.5) / (FRAME * oversample)
    raw = 2 * ((x * ratio) % 1.0) - 1
    n, fade = partials()
    spectrum = np.fft.rfft(raw) / len(raw)
    out = np.zeros(FRAME // 2 + 1, complex)
    out[n] = spectrum[n] * fade
    return level(np.fft.irfft(out, FRAME) * FRAME)


def tables():
    return {
        "pulse": np.array([pulse_frame(0.5 * 0.2**p) for p in np.linspace(0, 1, 64)]),
        # Many frames, because the slave's edge travels: with few, the crossfade would smear it.
        "sync": np.array([sync_frame(4.0**p) for p in np.linspace(0, 1, 256)]),
    }


def write_wav(path, frames):
    data = np.round(frames.ravel() * 32767).astype("<i2").tobytes()
    header = b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt "
    header += struct.pack("<IHHIIHH", 16, 1, 1, SAMPLE_RATE, SAMPLE_RATE * 2, 2, 16)
    path.write_bytes(header + b"data" + struct.pack("<I", len(data)) + data)


def build(library):
    folder = Path(library) / "Wavetables"
    folder.mkdir(parents=True, exist_ok=True)
    for name, frames in tables().items():
        assert np.abs(frames).max() < 1, f"{name} clips"
        write_wav(folder / f"{name}.wav", frames)
