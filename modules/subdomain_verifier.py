"""Resolve discovered hostnames to confirm which DNS names currently answer."""

import logging
from typing import Any

import dns.exception
import dns.resolver

logger = logging.getLogger(__name__)


class SubdomainVerifier:
    """Check A/AAAA resolution with bounded timeouts.

    Status values: ``resolved`` (at least one address), ``unresolved`` (the
    name does not exist or has no address records) and ``unknown`` (the
    resolver could not answer, e.g. timeout), which must not be read as absent.
    """

    def __init__(self, timeout: float = 3.0, resolver: dns.resolver.Resolver | None = None) -> None:
        self.resolver = resolver or dns.resolver.Resolver()
        self.resolver.timeout = timeout
        self.resolver.lifetime = timeout

    def verify(self, hostname: str) -> dict[str, Any]:
        """Return the resolution status and the addresses observed for one hostname."""
        addresses: list[str] = []
        for record_type in ("A", "AAAA"):
            try:
                answers = self.resolver.resolve(hostname, record_type)
            except (dns.resolver.NoAnswer, dns.resolver.NXDOMAIN):
                continue
            except dns.exception.DNSException as exc:
                logger.info("DNS lookup for %s %s failed: %s", hostname, record_type, exc)
                return {"hostname": hostname, "status": "unknown", "addresses": []}
            addresses.extend(str(answer) for answer in answers)

        if addresses:
            return {"hostname": hostname, "status": "resolved", "addresses": sorted(set(addresses))}
        return {"hostname": hostname, "status": "unresolved", "addresses": []}
