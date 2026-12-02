"""Tests for the shared hostname normalization rules in core.domain_names."""

import pytest

from core.domain_names import (
    canonical,
    is_subdomain_of,
    is_valid_domain,
    require_domain,
    to_ascii,
)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (" EXAMPLE.COM. ", "example.com"),
        ("Sub.Example.com", "sub.example.com"),
        ("café.it", "xn--caf-dma.it"),
        ("xn--caf-dma.it", "xn--caf-dma.it"),
        ("a-b.example.org", "a-b.example.org"),
    ],
)
def test_to_ascii_normalizes_valid_hostnames(raw, expected):
    assert to_ascii(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "localhost",
        "invalid hostname",
        "under_score.com",
        "-start.example.com",
        "end-.example.com",
        "a..b.com",
        "http://example.com",
        "example.com:443",
        "a" * 64 + ".com",
        ".".join(["a" * 50] * 6),
        None,
        42,
    ],
)
def test_to_ascii_rejects_invalid_hostnames(raw):
    assert to_ascii(raw) is None


def test_wildcard_prefix_is_only_removed_when_allowed():
    assert to_ascii("*.example.com", allow_wildcard=True) == "example.com"
    assert to_ascii("*.example.com") is None


@pytest.mark.parametrize(
    ("raw", "valid"),
    [
        ("example.com", True),
        ("example.xn--p1ai", True),
        ("пример.рф", True),
        ("example.c", False),
        ("example.123", False),
        ("invalid_domain", False),
    ],
)
def test_is_valid_domain_requires_a_proper_top_level_label(raw, valid):
    assert is_valid_domain(raw) is valid


def test_require_domain_raises_a_user_facing_error():
    assert require_domain("Example.com.") == "example.com"
    with pytest.raises(ValueError, match="non è valido"):
        require_domain("not a domain")


def test_canonical_only_trims_and_lowercases():
    assert canonical("  WWW.Example.COM. ") == "www.example.com"


def test_is_subdomain_of_respects_label_boundaries():
    assert is_subdomain_of("mail.example.com", "example.com")
    assert not is_subdomain_of("example.com", "example.com")
    assert not is_subdomain_of("fakeexample.com", "example.com")
