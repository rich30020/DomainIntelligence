"""Network adapters tested against simulated HTTP and DNS responses (no real traffic)."""

import dns.exception
import dns.resolver
import httpx

from app_info import USER_AGENT
from modules.dns_analyzer import DNSAnalyzer
from modules.sources import CRTSHSource, HackerTargetSource, OTXSource
from modules.subdomain_verifier import SubdomainVerifier
from services.rdap_service import RDAPService


def transport(handler):
    """Build an httpx transport that answers every request with ``handler``."""
    return httpx.MockTransport(handler)


# --------------------------------------------------------------------- crt.sh
def test_crtsh_parses_names_and_removes_wildcards():
    seen = {}

    def handler(request):
        seen["params"] = dict(request.url.params)
        seen["agent"] = request.headers["User-Agent"]
        return httpx.Response(
            200,
            json=[
                {"name_value": "*.example.com\nwww.example.com"},
                {"name_value": "API.example.com."},
                {"name_value": "example.com"},
            ],
        )

    result = CRTSHSource(transport=transport(handler)).search("example.com")

    assert result.success
    assert [item.hostname for item in result.observations] == ["api.example.com", "www.example.com"]
    assert seen["params"] == {"q": "%.example.com", "output": "json"}
    assert seen["agent"] == USER_AGENT


def test_crtsh_reports_http_errors_without_raising():
    result = CRTSHSource(transport=transport(lambda request: httpx.Response(502))).search(
        "example.com"
    )
    assert not result.success
    assert "502" in result.error
    assert result.observations == []


def test_crtsh_rejects_unexpected_payload():
    result = CRTSHSource(
        transport=transport(lambda request: httpx.Response(200, json={"error": "x"}))
    ).search("example.com")
    assert not result.success


# --------------------------------------------------------------- HackerTarget
def test_hackertarget_parses_hostname_ip_lines():
    body = "www.example.com,192.0.2.1\nmail.example.com,192.0.2.2\nbroken line"
    result = HackerTargetSource(
        transport=transport(lambda request: httpx.Response(200, text=body))
    ).search("example.com")

    assert result.success
    assert [(item.hostname, item.ip) for item in result.observations] == [
        ("www.example.com", "192.0.2.1"),
        ("mail.example.com", "192.0.2.2"),
    ]


def test_hackertarget_quota_message_is_an_error():
    message = "API count exceeded - Increase Quota with Membership"
    result = HackerTargetSource(
        transport=transport(lambda request: httpx.Response(200, text=message))
    ).search("example.com")
    assert not result.success
    assert result.error == message


# ------------------------------------------------------------------------ OTX
def test_otx_parses_passive_dns_and_sends_api_key():
    seen = {}

    def handler(request):
        seen["key"] = request.headers.get("X-OTX-API-KEY")
        seen["path"] = request.url.path
        return httpx.Response(
            200,
            json={
                "passive_dns": [
                    {
                        "hostname": "VPN.example.com.",
                        "address": "192.0.2.7",
                        "first": "2025-01-01T00:00:00",
                        "last": "2026-01-01T00:00:00",
                    },
                    {"address": "192.0.2.8"},
                ]
            },
        )

    result = OTXSource(api_key="secret", transport=transport(handler)).search("example.com")

    assert result.success
    assert len(result.observations) == 1
    observation = result.observations[0]
    assert (observation.hostname, observation.ip) == ("vpn.example.com", "192.0.2.7")
    assert observation.last_seen == "2026-01-01T00:00:00"
    assert seen == {"key": "secret", "path": "/api/v1/indicators/domain/example.com/passive_dns"}


def test_otx_timeout_is_reported():
    def handler(request):
        raise httpx.ReadTimeout("timed out", request=request)

    result = OTXSource(transport=transport(handler)).search("example.com")
    assert not result.success
    assert "ReadTimeout" in result.error


# ----------------------------------------------------------------------- RDAP
def test_rdap_extracts_registrar_and_nameservers():
    payload = {
        "ldhName": "EXAMPLE.COM",
        "entities": [{"roles": ["registrar"], "vcardArray": ["vcard", [["fn", {}, "text", "R"]]]}],
        "nameservers": [{"ldhName": "A.IANA-SERVERS.NET"}],
        "status": ["active"],
    }
    result = RDAPService(
        transport=transport(lambda request: httpx.Response(200, json=payload))
    ).get_domain_info("example.com")

    assert result["status"] == "found"
    assert result["registrar"] == ["vcard", [["fn", {}, "text", "R"]]]
    assert result["nameservers"] == ["A.IANA-SERVERS.NET"]


def test_rdap_distinguishes_not_found_timeout_and_errors():
    def service(handler):
        return RDAPService(transport=transport(handler))

    assert service(lambda r: httpx.Response(404)).get_domain_info("x.com")["status"] == "not_found"
    assert service(lambda r: httpx.Response(500)).get_domain_info("x.com")["status"] == "http_error"

    def timeout(request):
        raise httpx.ConnectTimeout("slow", request=request)

    assert service(timeout).get_domain_info("x.com")["status"] == "timeout"


# ------------------------------------------------------------------------ DNS
class FakeResolver:
    """Minimal stand-in for dns.resolver.Resolver driven by a lookup table."""

    def __init__(self, answers):
        self.answers = answers
        self.timeout = self.lifetime = None

    def resolve(self, name, record_type):
        value = self.answers.get((name, record_type), dns.resolver.NoAnswer())
        if isinstance(value, Exception):
            raise value
        return value


def test_verifier_resolves_and_deduplicates_addresses():
    resolver = FakeResolver(
        {
            ("a.example.com", "A"): ["192.0.2.1", "192.0.2.1"],
            ("a.example.com", "AAAA"): ["2001:db8::1"],
        }
    )
    result = SubdomainVerifier(resolver=resolver).verify("a.example.com")
    assert result == {
        "hostname": "a.example.com",
        "status": "resolved",
        "addresses": ["192.0.2.1", "2001:db8::1"],
    }


def test_verifier_separates_missing_names_from_unknown_answers():
    missing = FakeResolver({("gone.example.com", "A"): dns.resolver.NXDOMAIN()})
    assert SubdomainVerifier(resolver=missing).verify("gone.example.com")["status"] == "unresolved"

    slow = FakeResolver({("slow.example.com", "A"): dns.exception.Timeout()})
    assert SubdomainVerifier(resolver=slow).verify("slow.example.com")["status"] == "unknown"


def test_dns_analyzer_reports_lookups_that_could_not_be_completed():
    resolver = FakeResolver(
        {
            ("example.com", "A"): ["93.184.216.34"],
            ("example.com", "MX"): dns.exception.Timeout(),
            ("example.com", "NS"): dns.resolver.NoNameservers(),
        }
    )
    report = DNSAnalyzer(resolver=resolver).analyze("example.com")

    assert report["records"]["A"] == ["93.184.216.34"]
    assert report["records"]["TXT"] == []
    assert report["errors"] == {"MX": "Timeout", "NS": "NoNameservers"}
