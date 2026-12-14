"""Common adapter interface for all measurement devices."""

from __future__ import annotations

from abc import ABC, abstractmethod
from types import TracebackType

from ultramotion.core.types import Sample, StreamMetadata


class DeviceAdapter(ABC):
    """Interface every modality (Qualisys, Xsens, ultrasound, mock) implements.

    Lifecycle: ``connect()`` -> ``start()`` -> repeated ``read()`` -> ``stop()``
    -> ``close()``. The context-manager form handles connect/close.

    Contract for implementers:
        * ``read()`` returns samples in arrival order and never silently drops
          or resamples them. If the device drops data, expose it through
          ``Sample.sequence`` gaps or timestamps; do not hide it.
        * Timestamps are seconds in the clock named by ``Sample.clock_source``.
        * ``metadata`` is available after ``connect()`` and is stored with
          every recording.
    """

    @abstractmethod
    def connect(self) -> None:
        """Open the connection to the device or file. Idempotent failure: raise on error."""

    @abstractmethod
    def start(self) -> None:
        """Begin streaming / acquisition."""

    @abstractmethod
    def stop(self) -> None:
        """Stop streaming / acquisition. Must be safe to call twice."""

    @abstractmethod
    def read(self, max_samples: int = 1) -> list[Sample]:
        """Return up to ``max_samples`` available samples, oldest first.

        Non-blocking: returns an empty list when nothing is available.
        """

    @abstractmethod
    def close(self) -> None:
        """Release all resources. Must be safe to call twice."""

    @property
    @abstractmethod
    def metadata(self) -> StreamMetadata:
        """Stream metadata (rate, units, frame, clock source, versions)."""

    def __enter__(self) -> "DeviceAdapter":
        self.connect()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        try:
            self.stop()
        finally:
            self.close()
