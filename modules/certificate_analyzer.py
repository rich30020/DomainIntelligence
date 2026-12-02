"""Inspect TLS certificate metadata for explicitly authorized hostnames."""

import ipaddress
import socket
import ssl
from typing import Any


class CertificateAnalyzer:
    """Inspect certificate metadata without sending application credentials."""

    def __init__(self, timeout: float = 5.0) -> None:
        self.timeout = timeout

    def analyze(self, domain: str) -> dict[str, Any]:
        """Connect to the hostname and return its presented TLS certificate details.

        Every resolved address must be globally routable; private, loopback and
        link-local destinations are refused before any connection is opened.
        """
        try:
            addresses = socket.getaddrinfo(domain, 443, type=socket.SOCK_STREAM)

            public_addresses = []

            for address in addresses:
                ip = ipaddress.ip_address(address[4][0])

                if not ip.is_global:
                    return {
                        "success": False,
                        "status": "blocked_address",
                        "message": ("Destinazione non pubblica: connessione bloccata."),
                    }

                public_addresses.append(str(ip))

            if not public_addresses:
                return {"success": False, "status": "no_address"}

            context = ssl.create_default_context()

            with (
                socket.create_connection((domain, 443), timeout=self.timeout) as connection,
                context.wrap_socket(connection, server_hostname=domain) as secure_connection,
            ):
                certificate = secure_connection.getpeercert()
                if not certificate:
                    return {"success": False, "status": "no_certificate"}

                return {
                    "success": True,
                    "status": "retrieved",
                    "subject": certificate.get("subject", []),
                    "issuer": certificate.get("issuer", []),
                    "not_before": certificate.get("notBefore"),
                    "not_after": certificate.get("notAfter"),
                    "subject_alt_names": certificate.get("subjectAltName", []),
                    "tls_version": secure_connection.version(),
                    "resolved_addresses": sorted(set(public_addresses)),
                }

        except TimeoutError:
            return {"success": False, "status": "timeout"}

        except ssl.SSLError as exc:
            return {"success": False, "status": "ssl_error", "message": str(exc)}

        except OSError as exc:
            return {"success": False, "status": "connection_error", "message": str(exc)}
