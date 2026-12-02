"""Query Certificate Transparency logs (crt.sh) for publicly logged certificate names."""

import logging

import httpx

from modules.sources.base import HostObservation, HttpSource, SourceResult

logger = logging.getLogger(__name__)


class CRTSHSource(HttpSource):
    """Retrieve DNS names from publicly logged Certificate Transparency entries."""

    name = "crtsh"
    timeout = 20.0
    URL = "https://crt.sh/"

    def search(self, domain: str) -> SourceResult:
        """Return every certificate name under ``domain`` (wildcards removed)."""
        try:
            with self._client() as client:
                response = client.get(self.URL, params={"q": f"%.{domain}", "output": "json"})
                response.raise_for_status()
                records = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("crt.sh query failed for %s: %s", domain, exc)
            return self._failure(exc)

        if not isinstance(records, list):
            return self._failure(ValueError("Formato risposta CT non valido."))

        names: set[str] = set()
        for record in records:
            if not isinstance(record, dict):
                continue
            for name in str(record.get("name_value", "")).splitlines():
                name = name.strip().lower().rstrip(".").removeprefix("*.")
                if name and name != domain:
                    names.add(name)

        return SourceResult(
            source=self.name,
            observations=[
                HostObservation(hostname=name, source=self.name) for name in sorted(names)
            ],
        )
