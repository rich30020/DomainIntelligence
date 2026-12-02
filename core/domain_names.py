"""Single source of truth for hostname normalization and validation.

Every component that accepts a domain name (scan engine, scope, analysis
modules, IOC store) uses these helpers, so the same input is accepted or
rejected consistently across the application.
"""

import re

_LABEL = re.compile(r"(?!-)[a-z0-9-]{1,63}(?<!-)")
_TLD = re.compile(r"[a-z]{2,63}|xn--[a-z0-9-]{1,59}")
MAX_HOSTNAME_LENGTH = 253


def canonical(value: str) -> str:
    """Trim, lowercase and drop the trailing root dot, without validating."""
    return value.strip().lower().rstrip(".")


def to_ascii(value: object, *, allow_wildcard: bool = False) -> str | None:
    """Return the IDNA (ASCII) form of a hostname, or ``None`` if it is invalid.

    ``allow_wildcard`` strips a leading ``*.`` as found in certificate names.
    A valid hostname has at least two labels; each label is 1-63 characters
    of letters, digits or hyphens and does not start or end with a hyphen.
    """
    if not isinstance(value, str):
        return None

    name = canonical(value)
    if allow_wildcard and name.startswith("*."):
        name = name[2:]
    if not name:
        return None

    try:
        name = name.encode("idna").decode("ascii")
    except UnicodeError:
        # Empty labels, labels longer than 63 characters or invalid code points.
        return None

    labels = name.split(".")
    if len(name) > MAX_HOSTNAME_LENGTH or len(labels) < 2:
        return None
    if not all(_LABEL.fullmatch(label) for label in labels):
        return None
    return name


def is_valid_domain(value: object) -> bool:
    """Return whether ``value`` is a valid domain with an alphabetic or IDN top-level label."""
    name = to_ascii(value)
    return name is not None and _TLD.fullmatch(name.rsplit(".", 1)[1]) is not None


def require_domain(value: object) -> str:
    """Return the normalized domain or raise ``ValueError`` with a user-facing message."""
    name = to_ascii(value)
    if name is None or not is_valid_domain(name):
        raise ValueError("Il dominio inserito non è valido.")
    return name


def is_subdomain_of(hostname: str, root_domain: str) -> bool:
    """Return whether ``hostname`` is strictly below ``root_domain``."""
    return hostname != root_domain and hostname.endswith("." + root_domain)
