"""CertificateAnalyzer tested with simulated DNS answers and TLS sockets."""

import socket
from contextlib import contextmanager

import pytest

from modules import certificate_analyzer
from modules.certificate_analyzer import CertificateAnalyzer


def _answers(*addresses):
    return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (address, 443)) for address in addresses]


class FakeTLSSocket:
    def __init__(self, certificate):
        self._certificate = certificate

    def getpeercert(self):
        return self._certificate

    def version(self):
        return "TLSv1.3"

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeContext:
    def __init__(self, certificate):
        self.certificate = certificate

    def wrap_socket(self, connection, server_hostname):
        assert server_hostname == "example.com"
        return FakeTLSSocket(self.certificate)


@pytest.fixture
def network(monkeypatch):
    """Configure DNS answers and the certificate presented by the fake server."""

    def configure(addresses, certificate=None, connect_error=None):
        monkeypatch.setattr(
            certificate_analyzer.socket, "getaddrinfo", lambda *a, **k: _answers(*addresses)
        )

        @contextmanager
        def create_connection(address, timeout):
            if connect_error:
                raise connect_error
            yield object()

        monkeypatch.setattr(certificate_analyzer.socket, "create_connection", create_connection)
        monkeypatch.setattr(
            certificate_analyzer.ssl, "create_default_context", lambda: FakeContext(certificate)
        )

    return configure


@pytest.mark.parametrize("private", ["10.0.0.5", "127.0.0.1", "169.254.1.1", "192.168.1.10"])
def test_non_public_destinations_are_refused(network, private):
    network(["93.184.216.34", private])
    assert CertificateAnalyzer().analyze("example.com")["status"] == "blocked_address"


def test_missing_addresses_are_reported(network):
    network([])
    assert CertificateAnalyzer().analyze("example.com")["status"] == "no_address"


def test_certificate_details_are_returned(network):
    certificate = {
        "subject": ((("commonName", "example.com"),),),
        "issuer": ((("organizationName", "Test CA"),),),
        "notBefore": "Jan  1 00:00:00 2026 GMT",
        "notAfter": "Jan  1 00:00:00 2027 GMT",
        "subjectAltName": (("DNS", "example.com"),),
    }
    network(["93.184.216.34"], certificate=certificate)

    result = CertificateAnalyzer().analyze("example.com")

    assert result["status"] == "retrieved"
    assert result["tls_version"] == "TLSv1.3"
    assert result["not_after"] == "Jan  1 00:00:00 2027 GMT"
    assert result["resolved_addresses"] == ["93.184.216.34"]


def test_missing_certificate_does_not_crash(network):
    # Regression: getpeercert() may return None; the analyzer used to call .get() on it.
    network(["93.184.216.34"], certificate=None)
    assert CertificateAnalyzer().analyze("example.com")["status"] == "no_certificate"


def test_timeout_is_reported(network):
    network(["93.184.216.34"], connect_error=TimeoutError("slow"))
    assert CertificateAnalyzer().analyze("example.com")["status"] == "timeout"
