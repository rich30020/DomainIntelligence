"""Tests: Subdomain discovery: normalization, sources and DNS verification."""

import threading
import time
from threading import Event
from unittest.mock import Mock

from core import ScanContext, ScanMode, ScanScope
from modules.sources.base import HostObservation, SourceResult
from modules.subdomain_finder import SubdomainFinder
from modules.subdomain_normalizer import SubdomainNormalizer


def test_normalize_hostname():
    normalizer = SubdomainNormalizer()

    result = normalizer.normalize("*.WWW.EXAMPLE.COM.")

    assert result == "www.example.com"


def test_reject_invalid_hostname():
    normalizer = SubdomainNormalizer()

    assert normalizer.normalize("invalid hostname") is None


def test_domain_boundary():
    normalizer = SubdomainNormalizer()

    assert normalizer.belongs_to_domain("mail.example.com", "example.com")

    assert not normalizer.belongs_to_domain("fakeexample.com", "example.com")


def test_remove_duplicates():
    normalizer = SubdomainNormalizer()

    records = [
        {"hostname": "www.example.com", "source": "crtsh"},
        {"hostname": "WWW.EXAMPLE.COM.", "source": "otx"},
    ]

    result = normalizer.process("example.com", records)

    assert len(result) == 1

    assert set(result[0]["sources"]) == {"crtsh", "otx"}


def _context():
    return ScanContext(
        scan_id="test-id",
        domain="example.com",
        scope=ScanScope(root_domain="example.com", mode=ScanMode.PASSIVE),
        started_at="test",
    )


class FakeSource:
    def __init__(self, name, result=None, error=None):
        self.name = name
        self._result = result
        self._error = error

    def search(self, domain):
        if self._error:
            raise self._error
        return self._result


def test_subdomain_finder_merges_sources_and_verifies_dns():
    source = FakeSource(
        "test_source",
        SourceResult(
            "test_source",
            [
                HostObservation("www.example.com", "test_source", ip="192.0.2.1"),
                HostObservation("mail.example.com", "test_source", ip="192.0.2.2"),
            ],
        ),
    )
    verifier = Mock()
    verifier.verify = Mock(
        side_effect=lambda hostname: {
            "mail.example.com": {"status": "unresolved", "addresses": []},
            "www.example.com": {"status": "resolved", "addresses": ["192.0.2.1"]},
        }[hostname]
    )

    result = SubdomainFinder(sources=[source], verifier=verifier).run(_context(), Event())

    assert result["total_discovered"] == 2
    assert [item["hostname"] for item in result["subdomains"]] == [
        "mail.example.com",
        "www.example.com",
    ]
    assert result["subdomains"][1]["status"] == "resolved"
    assert result["sources"] == [
        {"source": "test_source", "success": True, "count": 2, "error": None}
    ]


def test_failing_source_does_not_discard_the_others():
    good = FakeSource("good", SourceResult("good", [HostObservation("api.example.com", "good")]))
    broken = FakeSource("broken", error=RuntimeError("boom"))
    verifier = Mock()
    verifier.verify = Mock(return_value={"status": "resolved", "addresses": ["192.0.2.9"]})

    result = SubdomainFinder(sources=[broken, good], verifier=verifier).run(_context(), Event())

    assert [item["hostname"] for item in result["subdomains"]] == ["api.example.com"]
    statuses = {item["source"]: item for item in result["sources"]}
    assert statuses["broken"]["success"] is False
    assert "boom" in statuses["broken"]["error"]
    assert statuses["good"]["success"] is True


def test_dns_verification_runs_in_parallel_and_keeps_order():
    hostnames = [f"h{index:02d}.example.com" for index in range(40)]
    source = FakeSource("s", SourceResult("s", [HostObservation(name, "s") for name in hostnames]))
    active = {"now": 0, "max": 0}
    lock = threading.Lock()

    def slow_verify(hostname):
        with lock:
            active["now"] += 1
            active["max"] = max(active["max"], active["now"])
        time.sleep(0.02)
        with lock:
            active["now"] -= 1
        return {"status": "resolved", "addresses": [hostname.split(".")[0]]}

    verifier = Mock()
    verifier.verify = Mock(side_effect=slow_verify)

    result = SubdomainFinder(sources=[source], verifier=verifier).run(_context(), Event())

    assert active["max"] > 1
    assert [item["ip_addresses"] for item in result["subdomains"]] == [
        [name.split(".")[0]] for name in hostnames
    ]


def test_cancelled_scan_skips_dns_verification():
    source = FakeSource("s", SourceResult("s", [HostObservation("a.example.com", "s")]))
    verifier = Mock()
    cancelled = Event()
    cancelled.set()

    result = SubdomainFinder(sources=[source], verifier=verifier).run(_context(), cancelled)

    verifier.verify.assert_not_called()
    assert result["cancelled"] is True
