import pytest

from ultramotion.adapters import MockAdapter
from ultramotion.core import ClockSource, Sample, check_timestamps


def _samples(times, seqs=None, clock=ClockSource.SIMULATED):
    seqs = seqs if seqs is not None else [None] * len(times)
    return [Sample(timestamp_s=t, clock_source=clock, data=0.0, sequence=q) for t, q in zip(times, seqs)]


def test_clean_stream_is_ok():
    with MockAdapter(rate_hz=100.0) as dev:
        dev.start()
        report = check_timestamps(dev.read(200), nominal_rate_hz=100.0)
    assert report.ok


def test_detects_non_monotonic_and_duplicate():
    report = check_timestamps(_samples([0.00, 0.01, 0.005, 0.005, 0.02]), nominal_rate_hz=100.0)
    assert report.non_monotonic == [2]
    assert report.duplicates == [3]
    assert not report.ok


def test_detects_gap_and_sequence_gap_from_dropped_frames():
    with MockAdapter(rate_hz=100.0, drop_frames={5}) as dev:
        dev.start()
        report = check_timestamps(dev.read(10), nominal_rate_hz=100.0)
    assert report.gaps == [5]
    assert report.sequence_gaps == [5]


def test_detects_mixed_clock_sources():
    mixed = _samples([0.0, 0.01], clock=ClockSource.QUALISYS)
    mixed.append(Sample(timestamp_s=0.02, clock_source=ClockSource.XSENS, data=0.0))
    assert check_timestamps(mixed, nominal_rate_hz=100.0).mixed_clock_sources


def test_rejects_bad_rate():
    with pytest.raises(ValueError):
        check_timestamps([], nominal_rate_hz=0.0)
