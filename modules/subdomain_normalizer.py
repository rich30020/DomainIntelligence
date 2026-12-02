"""Normalize discovered hostnames and enforce the requested parent-domain boundary."""

from typing import Any

from core.domain_names import is_subdomain_of, to_ascii


class SubdomainNormalizer:
    """Normalize and deduplicate subdomain candidates from multiple sources."""

    @staticmethod
    def normalize(hostname: object) -> str | None:
        """Return a lowercase IDNA hostname (wildcard prefix removed) or ``None``."""
        return to_ascii(hostname, allow_wildcard=True)

    @staticmethod
    def belongs_to_domain(hostname: str, root_domain: str) -> bool:
        """Return whether ``hostname`` is a subdomain of ``root_domain``."""
        return is_subdomain_of(hostname, root_domain)

    def process(self, root_domain: str, records: list[dict]) -> list[dict]:

        normalized: dict[str, dict[str, Any]] = {}

        for record in records:
            hostname = self.normalize(record.get("hostname", ""))

            if not hostname:
                continue

            if not self.belongs_to_domain(hostname, root_domain):
                continue

            if hostname not in normalized:
                normalized[hostname] = {
                    "hostname": hostname,
                    "sources": [],
                    "ip_addresses": [],
                    "first_seen": None,
                    "last_seen": None,
                    "status": "not_verified",
                }

            item = normalized[hostname]

            source = record.get("source")

            if source and source not in item["sources"]:
                item["sources"].append(source)

            ip = record.get("ip")

            if ip and ip not in item["ip_addresses"]:
                item["ip_addresses"].append(ip)

            first_seen = record.get("first_seen")
            last_seen = record.get("last_seen")

            if first_seen:
                item["first_seen"] = (
                    first_seen if not item["first_seen"] else min(item["first_seen"], first_seen)
                )

            if last_seen:
                item["last_seen"] = (
                    last_seen if not item["last_seen"] else max(item["last_seen"], last_seen)
                )

        return sorted(normalized.values(), key=lambda item: item["hostname"])
