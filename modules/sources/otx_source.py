"""Query AlienVault OTX passive DNS data for a domain."""

import logging

import httpx

from modules.sources.base import HostObservation, HttpSource, SourceResult

logger = logging.getLogger(__name__)


class OTXSource(HttpSource):
    """Retrieve passive DNS observations from AlienVault OTX."""

    name = "otx"
    timeout = 20.0
    BASE_URL = "https://otx.alienvault.com/api/v1/indicators/domain/"

    def __init__(
        self,
        api_key: str | None = None,
        timeout: float | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        super().__init__(timeout=timeout, transport=transport)
        self.api_key = api_key

    def search(self, domain: str) -> SourceResult:
        """Return passive DNS hostnames, using the API key when configured."""
        headers = {"Accept": "application/json"}
        if self.api_key:
            headers["X-OTX-API-KEY"] = self.api_key

        try:
            with self._client(headers) as client:
                response = client.get(f"{self.BASE_URL}{domain}/passive_dns")
                response.raise_for_status()
                data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            logger.warning("OTX query failed for %s: %s", domain, exc)
            return self._failure(exc)

        records = data.get("passive_dns", []) if isinstance(data, dict) else None
        if not isinstance(records, list):
            return self._failure(ValueError("Formato risposta OTX non valido."))

        observations = [
            HostObservation(
                hostname=str(record["hostname"]).lower().rstrip("."),
                source=self.name,
                ip=record.get("address"),
                first_seen=record.get("first"),
                last_seen=record.get("last"),
            )
            for record in records
            if isinstance(record, dict) and record.get("hostname")
        ]
        return SourceResult(source=self.name, observations=observations)
