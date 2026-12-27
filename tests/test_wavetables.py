import numpy as np
import pytest
import wavetables as w


@pytest.fixture(scope="module")
def tables():
    return w.tables()


def test_every_frame_is_one_cycle_at_one_level(tables):
    for name, frames in tables.items():
        assert frames.shape[1] == w.FRAME
        assert np.abs(frames).max() < 1, name
        assert np.allclose(frames.mean(1), 0, atol=1e-9), name
        assert np.allclose(np.sqrt((frames**2).mean(1)), w.LEVEL, atol=1e-6), name


def test_no_partials_above_the_stated_limit(tables):
    for frames in tables.values():
        spectrum = np.abs(np.fft.rfft(frames, axis=1))
        assert spectrum[:, w.PARTIALS + 1 :].max() < 1e-6 * spectrum.max()


def test_pulse_runs_from_a_square_to_a_sliver(tables):
    high = (tables["pulse"] > 0).mean(1)
    spectrum = np.abs(np.fft.rfft(tables["pulse"][0]))
    assert spectrum[2] < 1e-6 * spectrum[1]  # a square has no even partials
    assert high[-1] == pytest.approx(0.10, abs=0.02)


def test_sync_starts_as_a_saw_and_climbs_two_octaves(tables):
    first, last = np.abs(np.fft.rfft(tables["sync"][[0, -1]], axis=1))
    assert first[1] / first[2] == pytest.approx(2, rel=0.02)
    assert np.argmax(first) == 1
    assert np.argmax(last) == 4


def test_neighbouring_frames_stay_close(tables):
    for name, frames in tables.items():
        step = np.sqrt((np.diff(frames, axis=0) ** 2).mean(1)) / w.LEVEL
        assert step.max() < 0.45, name
