"""Checks for timestamp problems that invalidate synchronization.

Flags: non-monotonic timestamps, gaps (dropped frames), repeated timestamps,
sequence-counter gaps, and mixed clock sources.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Sequence

from ultramotion.core.types import Sample

logger = logging.getLogger(__name__)


@dataclass
class TimestampReport:
    """Result of :func:`check_timestamps`. Indices refer to the input list."""

    n_samples: int
    non_monotonic: list[int] = field(default_factory=list)  # t[i] < t[i-1]
    duplicates: list[int] = field(default_factory=list)  # t[i] == t[i-1]
    gaps: list[int] = field(default_factory=list)  # dt much larger than nominal
    sequence_gaps: list[int] = field(default_factory=list)  # counter skipped
    mixed_clock_sources: bool = False

    @property
    def ok(self) -> bool:
        return not (
            self.non_monotonic
            or self.duplicates
            or self.gaps
            or self.sequence_gaps
            or self.mixed_clock_sources
        )


def check_timestamps(
    samples: Sequence[Sample],
    nominal_rate_hz: float,
    gap_factor: float = 1.5,
) -> TimestampReport:
    """Check one stream's timestamps.

    Args:
        samples: Samples of ONE stream, in arrival order.
        nominal_rate_hz: Expected sampling rate.
        gap_factor: A step larger than ``gap_factor / nominal_rate_hz`` counts as a gap.

    Returns:
        A report. Nothing is modified or dropped; the caller decides what to do.
    """
    if nominal_rate_hz <= 0:
        raise ValueError("nominal_rate_hz must be positive")

    report = TimestampReport(n_samples=len(samples))
    if len(samples) < 2:
        return report

    report.mixed_clock_sources = len({s.clock_source for s in samples}) > 1
    max_dt = gap_factor / nominal_rate_hz

    for i in range(1, len(samples)):
        prev, cur = samples[i - 1], samples[i]
        dt = cur.timestamp_s - prev.timestamp_s
        if dt < 0:
            report.non_monotonic.append(i)
        elif dt == 0:
            report.duplicates.append(i)
        elif dt > max_dt:
            report.gaps.append(i)
        if (
            prev.sequence is not None
            and cur.sequence is not None
            and cur.sequence != prev.sequence + 1
        ):
            report.sequence_gaps.append(i)

    if not report.ok:
        logger.warning(
            "Timestamp problems: %d non-monotonic, %d duplicate, %d gaps, "
            "%d sequence gaps, mixed clocks=%s",
            len(report.non_monotonic),
            len(report.duplicates),
            len(report.gaps),
            len(report.sequence_gaps),
            report.mixed_clock_sources,
        )
    return report
