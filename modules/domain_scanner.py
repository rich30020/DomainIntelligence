"""Collect public domain registration, DNS, and authorized TLS metadata."""

import logging
from threading import Event
from typing import Any

from core.domain_names import require_domain
from core.scanner_engine import ScanContext
from core.scope_manager import ScanMode
from models.domain import Domain
from modules.certificate_analyzer import CertificateAnalyzer
from modules.dns_analyzer import DNSAnalyzer
from services.rdap_service import RDAPService

logger = logging.getLogger(__name__)


class DomainScanner:
    """Orchestrate domain validation and independent RDAP, DNS, and TLS checks.

    RDAP and DNS use publicly available information. The direct TLS check is
    gated by the authorization scope so it is not treated as a passive lookup.
    """

    name = "domain_scanner"

    # DNS and RDAP are public-data lookups. Direct TLS inspection is a separate
    # operation because the scanner requires explicit authorization for it.
    requires_active = False

    def __init__(self) -> None:

        self.rdap_service = RDAPService()
        self.dns_analyzer = DNSAnalyzer()
        self.certificate_analyzer = CertificateAnalyzer()

    def run(self, context: ScanContext, cancellation_event: Event) -> dict[str, Any]:
        """Collect domain metadata and return it in the module result schema."""

        original_domain = context.domain

        domain = require_domain(original_domain)

        domain_model = Domain(
            name=original_domain,
            normalized_name=domain,
            tld=domain.rsplit(".", 1)[-1],
            is_valid=True,
        )

        results: dict[str, Any] = {
            "domain": domain,
            "validation": {"success": True, "normalized": domain},
            "rdap": {},
            "dns": {},
            "certificate": {"status": "not_checked"},
        }

        # 1. Retrieve public registration metadata from RDAP.

        if cancellation_event.is_set():
            return results

        try:
            results["rdap"] = self.rdap_service.get_domain_info(domain)

        except Exception as exc:
            logger.exception("RDAP lookup crashed for %s", domain)
            results["rdap"] = {"success": False, "status": "error", "message": str(exc)}

        # 2. Collect public DNS records.

        if cancellation_event.is_set():
            return results

        try:
            results["dns"] = self.dns_analyzer.analyze(domain)

        except Exception as exc:
            logger.exception("DNS analysis crashed for %s", domain)
            results["dns"] = {"success": False, "status": "error", "message": str(exc)}

        # 3. Inspect TLS only when the declared scope authorizes active checks.

        if cancellation_event.is_set():
            return results

        authorized = (
            context.scope.mode == ScanMode.AUTHORIZED
            and context.scope.root_domain == domain
            and domain in context.scope.authorized_domains
        )

        if authorized:
            results["certificate"] = self.certificate_analyzer.analyze(domain)

        else:
            results["certificate"] = {
                "success": False,
                "status": "skipped",
                "message": (
                    "Verifica TLS diretta non eseguita: autorizzazione esplicita non disponibile."
                ),
            }

        # 4. Complete the normalized domain model.

        domain_model.rdap_info = results["rdap"]
        domain_model.dns_info = results["dns"]
        domain_model.certificate_info = results["certificate"]

        results["domain_model"] = {
            "name": domain_model.name,
            "normalized_name": domain_model.normalized_name,
            "tld": domain_model.tld,
            "is_valid": domain_model.is_valid,
        }

        return results
