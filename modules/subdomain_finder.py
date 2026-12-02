"""Discover subdomains from public sources, normalize them, and verify DNS."""

import logging
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from threading import Event
from typing import Any

from core.scanner_engine import ScanContext
from core.scope_manager import ScanMode
from modules.sources import CRTSHSource, HackerTargetSource, OTXSource
from modules.sources.base import SourceResult, SubdomainSource
from modules.subdomain_normalizer import SubdomainNormalizer
from modules.subdomain_verifier import SubdomainVerifier

logger = logging.getLogger(__name__)


class SubdomainFinder:
    """Combine passive data sources into a deduplicated subdomain inventory.

    Sources are queried concurrently and each failure is recorded on its own,
    so one unavailable provider does not discard the others. DNS verification
    then resolves the hostnames in parallel (A/AAAA only, no port probing).
    """

    name = "subdomain_finder"
    requires_active = False

    # Upper bound on concurrent DNS lookups: fast on large inventories while
    # staying polite to the configured resolver.
    DNS_WORKERS = 20

    def __init__(
        self,
        sources: Sequence[SubdomainSource] | None = None,
        verifier: SubdomainVerifier | None = None,
    ) -> None:
        self.sources: list[SubdomainSource] = list(
            sources or (CRTSHSource(), HackerTargetSource(), OTXSource())
        )
        self.normalizer = SubdomainNormalizer()
        self.verifier = verifier or SubdomainVerifier()

    def run(self, context: ScanContext, cancellation_event: Event) -> dict[str, Any]:
        """Collect, normalize, deduplicate, and verify discovered hostnames."""
        if context.scope.mode != ScanMode.PASSIVE:
            raise PermissionError("Il Subdomain Finder è configurato per la raccolta passiva.")

        domain = context.domain
        source_results = self._query_sources(domain, cancellation_event)

        raw_records = [
            asdict(observation) for result in source_results for observation in result.observations
        ]
        subdomains = self.normalizer.process(domain, raw_records)
        self._verify(subdomains, cancellation_event)

        return {
            "root_domain": domain,
            "total_discovered": len(subdomains),
            "sources": [result.summary() for result in source_results],
            "subdomains": subdomains,
            "cancelled": cancellation_event.is_set(),
        }

    def _query_sources(self, domain: str, cancellation_event: Event) -> list[SourceResult]:
        if cancellation_event.is_set() or not self.sources:
            return []
        with ThreadPoolExecutor(max_workers=len(self.sources)) as pool:
            return list(pool.map(lambda source: self._search(source, domain), self.sources))

    @staticmethod
    def _search(source: SubdomainSource, domain: str) -> SourceResult:
        # Sources report their own errors; this guard keeps an unexpected bug in
        # one adapter from discarding the results of the others.
        try:
            return source.search(domain)
        except Exception as exc:
            logger.exception("Source %s raised unexpectedly", source.name)
            return SourceResult(source=source.name, error=f"{type(exc).__name__}: {exc}")

    def _verify(self, subdomains: list[dict[str, Any]], cancellation_event: Event) -> None:
        """Resolve every hostname concurrently and merge the addresses found."""

        def verify(hostname: str) -> dict[str, Any] | None:
            if cancellation_event.is_set():
                return None
            return self.verifier.verify(hostname)

        if not subdomains:
            return
        workers = min(self.DNS_WORKERS, len(subdomains))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            verifications = list(pool.map(verify, [item["hostname"] for item in subdomains]))

        for subdomain, verification in zip(subdomains, verifications, strict=True):
            if verification is None:
                continue
            subdomain["status"] = verification["status"]
            for address in verification["addresses"]:
                if address not in subdomain["ip_addresses"]:
                    subdomain["ip_addresses"].append(address)
