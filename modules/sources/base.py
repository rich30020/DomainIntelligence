"""Shared contract for passive subdomain data sources."""

from dataclasses import dataclass, field
from typing import Protocol

import httpx

from app_info import USER_AGENT


@dataclass(frozen=True)
class HostObservation:
    """One hostname reported by a source, with optional DNS context."""

    hostname: str
    source: str
    ip: str | None = None
    first_seen: str | None = None
    last_seen: str | None = None


@dataclass
class SourceResult:
    """Outcome of one source query: observations, or the reason it failed."""

    source: str
    observations: list[HostObservation] = field(default_factory=list)
    error: str | None = None

    @property
    def success(self) -> bool:
        return self.error is None

    def summary(self) -> dict[str, object]:
        """Compact, JSON-friendly status stored with the scan result."""
        return {
            "source": self.source,
            "success": self.success,
            "count": len(self.observations),
            "error": self.error,
        }


class SubdomainSource(Protocol):
    """Interface implemented by every passive subdomain source."""

    name: str

    def search(self, domain: str) -> SourceResult:
        """Return the hostnames this source knows for ``domain``; never raise."""
        ...


class HttpSource:
    """Base class for sources queried over HTTPS.

    ``transport`` lets tests replace the network with ``httpx.MockTransport``.
    """

    name = "http"
    timeout = 20.0

    def __init__(
        self,
        timeout: float | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        if timeout is not None:
            self.timeout = timeout
        self._transport = transport

    def _client(self, headers: dict[str, str] | None = None) -> httpx.Client:
        return httpx.Client(
            timeout=self.timeout,
            follow_redirects=False,
            headers={"User-Agent": USER_AGENT, **(headers or {})},
            transport=self._transport,
        )

    def _failure(self, exc: Exception) -> SourceResult:
        return SourceResult(source=self.name, error=f"{type(exc).__name__}: {exc}")
