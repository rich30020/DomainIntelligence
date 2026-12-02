"""Query selected public DNS record types and normalize resolver responses."""

import logging
from typing import Any

import dns.exception
import dns.resolver

logger = logging.getLogger(__name__)


class DNSAnalyzer:
    """Collect public DNS records for a domain using bounded resolver timeouts.

    A record type that does not exist yields an empty list. A lookup that
    could not be completed (timeout, no reachable name server) is reported in
    ``errors`` so that "no record" and "unknown" are never confused.
    """

    RECORD_TYPES = ("A", "AAAA", "MX", "NS", "TXT", "CNAME", "SOA")

    def __init__(self, timeout: float = 3.0, resolver: dns.resolver.Resolver | None = None) -> None:
        self.timeout = timeout
        self.resolver = resolver or dns.resolver.Resolver()
        self.resolver.timeout = timeout
        self.resolver.lifetime = timeout

    def get_record(self, domain: str, record_type: str) -> list[str]:
        """Return the answers for one record type; raise ``DNSException`` if unknown."""
        try:
            answers = self.resolver.resolve(domain, record_type)
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
            return []
        return [str(answer) for answer in answers]

    def analyze(self, domain: str) -> dict[str, Any]:
        """Collect every configured record type into one structured report."""
        records: dict[str, list[str]] = {}
        errors: dict[str, str] = {}
        for record_type in self.RECORD_TYPES:
            try:
                records[record_type] = self.get_record(domain, record_type)
            except dns.exception.DNSException as exc:
                logger.info("DNS %s lookup for %s failed: %s", record_type, domain, exc)
                records[record_type] = []
                errors[record_type] = type(exc).__name__
        return {"domain": domain, "records": records, "errors": errors}
