"""Display names, icons and formatting rules shared by the interface pages."""

from dataclasses import dataclass
from datetime import UTC, datetime


@dataclass(frozen=True)
class ModuleInfo:
    """How an analysis module is presented in the interface."""

    key: str
    title: str
    description: str
    icon: str
    group: str  # "domain" or "images"
    default: bool
    needs_image: bool = False
    needs_comparison_image: bool = False


MODULES: tuple[ModuleInfo, ...] = (
    ModuleInfo(
        "domain_scanner",
        "Domain Scanner",
        "Registrazione RDAP e record DNS pubblici",
        "globe",
        "domain",
        True,
    ),
    ModuleInfo(
        "subdomain_finder",
        "Subdomain Finder",
        "Certificate Transparency, HackerTarget e OTX, con verifica DNS",
        "network",
        "domain",
        True,
    ),
    ModuleInfo(
        "similar_domain_analyzer",
        "Domini simili",
        "Varianti typosquatting e lookalike del dominio",
        "layers",
        "domain",
        True,
    ),
    ModuleInfo(
        "threat_intel_analyzer",
        "Threat Intelligence",
        "Confronto con gli indicatori di compromissione locali",
        "shield",
        "domain",
        True,
    ),
    ModuleInfo(
        "image_hash_analyzer",
        "Impronta immagine",
        "Hash percettivi di un'immagine locale",
        "hash",
        "images",
        False,
        needs_image=True,
    ),
    ModuleInfo(
        "image_similarity_analyzer",
        "Confronto immagini",
        "Similarità visiva tra due immagini locali",
        "compare",
        "images",
        False,
        needs_image=True,
        needs_comparison_image=True,
    ),
    ModuleInfo(
        "logo_detector",
        "Logo Detector",
        "Euristica basata sul nome del file",
        "tag",
        "images",
        False,
        needs_image=True,
    ),
)

MODULES_BY_KEY = {module.key: module for module in MODULES}

PASSIVE_SCHEDULE_MODULES = tuple(module for module in MODULES if module.group == "domain")


def module_title(key: str) -> str:
    """Return the readable module name, falling back to the technical key."""
    module = MODULES_BY_KEY.get(key)
    return module.title if module else key


# Scan status -> (label, tone used by badges and table cells)
SCAN_STATUS = {
    "completed": ("Completata", "success"),
    "cancelled": ("Annullata", "warning"),
    "failed": ("Non riuscita", "danger"),
    "running": ("In corso", "info"),
}

SUBDOMAIN_STATUS = {
    "resolved": ("Risolto", "success"),
    "unresolved": ("Non risolto", "muted"),
    "unknown": ("Sconosciuto", "warning"),
    "not_verified": ("Non verificato", "muted"),
}

RISK_LEVEL = {
    "critico": ("Critico", "danger"),
    "alto": ("Alto", "danger"),
    "medio": ("Medio", "warning"),
    "basso": ("Basso", "info"),
    "non_valutabile": ("Non valutabile", "neutral"),
}


def scan_status(status: str | None) -> tuple[str, str]:
    return SCAN_STATUS.get(status or "", (status or "Sconosciuto", "muted"))


_MONTHS = ("gen", "feb", "mar", "apr", "mag", "giu", "lug", "ago", "set", "ott", "nov", "dic")


def parse_timestamp(value) -> datetime | None:
    """Parse ISO text or datetimes; naive values are treated as UTC."""
    if value is None:
        return None
    if isinstance(value, datetime):
        parsed = value
    else:
        try:
            parsed = datetime.fromisoformat(str(value))
        except ValueError:
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed


def format_timestamp(value, with_seconds: bool = False) -> str:
    """Format a timestamp in local time, e.g. ``2 dic 2026, 09:41``."""
    parsed = parse_timestamp(value)
    if parsed is None:
        return "—"
    local = parsed.astimezone()
    clock = local.strftime("%H:%M:%S" if with_seconds else "%H:%M")
    return f"{local.day} {_MONTHS[local.month - 1]} {local.year}, {clock}"


def format_duration(start, end) -> str:
    """Return a compact duration such as ``1 min 12 s``."""
    started, completed = parse_timestamp(start), parse_timestamp(end)
    if started is None or completed is None:
        return "—"
    seconds = max(0, round((completed - started).total_seconds()))
    if seconds < 60:
        return f"{seconds} s"
    minutes, seconds = divmod(seconds, 60)
    if minutes < 60:
        return f"{minutes} min {seconds} s"
    hours, minutes = divmod(minutes, 60)
    return f"{hours} h {minutes} min"
