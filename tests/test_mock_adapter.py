import pytest

from ultramotion.adapters import MockAdapter
from ultramotion.core import ClockSource


def test_requires_connect_before_start():
    with pytest.raises(RuntimeError):
        MockAdapter().start()


def test_read_before_start_is_empty():
    adapter = MockAdapter()
    adapter.connect()
    assert adapter.read(5) == []


def test_offset_and_drift_are_applied():
    with MockAdapter(rate_hz=100.0, offset_s=0.25, drift_ppm=100.0) as dev:
        dev.start()
        samples = dev.read(1001)
    first, last = samples[0], samples[-1]
    assert first.timestamp_s == pytest.approx(0.25)
    host_elapsed = last.host_time_s - first.host_time_s  # 10 s
    dev_elapsed = last.timestamp_s - first.timestamp_s
    assert dev_elapsed - host_elapsed == pytest.approx(10.0 * 100e-6, rel=1e-6)
    assert all(s.clock_source is ClockSource.SIMULATED for s in samples)


def test_dropped_frames_leave_sequence_gaps():
    with MockAdapter(drop_frames={3, 4}) as dev:
        dev.start()
        seqs = [s.sequence for s in dev.read(6)]
    assert seqs == [0, 1, 2, 5, 6, 7]


def test_jitter_is_reproducible():
    def run():
        with MockAdapter(jitter_s=1e-3, seed=42) as dev:
            dev.start()
            return [s.timestamp_s for s in dev.read(10)]

    assert run() == run()
