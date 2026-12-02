"""Query the public HackerTarget host search for hostnames under a domain."""

import logging

import httpx

from modules.sources.base import HostObservation, HttpSource, SourceResult

logger = logging.getLogger(__name__)


class HackerTargetSource(HttpSource):
    """Retrieve ``hostname,ip`` observations from the HackerTarget Hostsearch API."""

    name = "hackertarget"
    timeout = 15.0
    URL = "https://api.hackertarget.com/hostsearch/"

    def search(self, domain: str) -> SourceResult:
        """Return hostnames and addresses; quota messages are reported as errors."""
        try:
            with self._client() as client:
                response = client.get(self.URL, params={"q": domain})
                response.raise_for_status()
                content = response.text.strip()
        except httpx.HTTPError as exc:
            logger.warning("HackerTarget query failed for %s: %s", domain, exc)
            return self._failure(exc)

        # The API answers with HTTP 200 and a plain-text message when the
        # free quota is exhausted or the query is rejected.
        if content.startswith(("error", "API count")):
            logger.warning("HackerTarget refused the query for %s: %s", domain, content)
            return SourceResult(source=self.name, error=content)

        observations = []
        for line in content.splitlines():
            hostname, separator, address = line.partition(",")
            if separator and hostname.strip():
                observations.append(
                    HostObservation(
                        hostname=hostname.strip().lower(),
                        source=self.name,
                        ip=address.strip() or None,
                    )
                )
        return SourceResult(source=self.name, observations=observations)
