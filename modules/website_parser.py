"""Extract comparison-friendly metadata from fetched HTML documents."""

from typing import Any
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
from bs4.element import Tag

_BLOCKED_SCHEMES = ("javascript:", "data:", "file:")


def _attr(tag: Tag | None, name: str) -> str:
    """Return a tag attribute as plain text (multi-valued attributes are joined)."""
    if tag is None:
        return ""
    value = tag.get(name)
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    return " ".join(value)


class WebsiteParser:
    """Parse page metadata and normalize safe asset references.

    The parser does not fetch extracted assets; it only returns references
    resolved against the supplied base URL.
    """

    @staticmethod
    def _safe_reference(value: str, base_url: str) -> str | None:
        """Resolve a reference while rejecting active and local-file schemes."""
        value = value.strip()
        if not value or value.lower().startswith(_BLOCKED_SCHEMES):
            return None

        absolute = urljoin(base_url, value)
        if urlparse(absolute).scheme not in ("http", "https"):
            return None
        return absolute

    def parse(self, html: str, base_url: str) -> dict[str, Any]:
        """Extract normalized title, description, branding, and asset metadata."""
        soup = BeautifulSoup(html, "html.parser")

        title = soup.title.get_text(" ", strip=True) if soup.title else None

        description_tag = soup.find("meta", attrs={"name": "description"})
        description = (
            _attr(description_tag, "content").strip() if isinstance(description_tag, Tag) else None
        )

        site_name_tag = soup.find("meta", attrs={"property": "og:site_name"})
        site_name = (
            _attr(site_name_tag, "content").strip() if isinstance(site_name_tag, Tag) else None
        )

        favicon = None
        for link in soup.find_all("link", href=True):
            if "icon" in _attr(link, "rel").lower():
                favicon = self._safe_reference(_attr(link, "href"), base_url)
                if favicon:
                    break

        logo_candidates: list[str] = []
        for image in soup.find_all("img"):
            description_text = " ".join(
                [_attr(image, "alt"), _attr(image, "id"), _attr(image, "class")]
            ).lower()
            if "logo" not in description_text:
                continue
            reference = self._safe_reference(_attr(image, "src"), base_url)
            if reference and reference not in logo_candidates:
                logo_candidates.append(reference)
            if len(logo_candidates) >= 10:
                break

        image_references: list[str] = []
        for image in soup.find_all("img", src=True):
            reference = self._safe_reference(_attr(image, "src"), base_url)
            if reference and reference not in image_references:
                image_references.append(reference)
            if len(image_references) >= 20:
                break

        tag_sequence = [tag.name for tag in soup.find_all() if tag.name][:500]

        return {
            "title": title,
            "description": description,
            "site_name": site_name,
            "favicon": favicon,
            "logo_candidates": logo_candidates,
            "image_references": image_references,
            "tag_sequence": tag_sequence,
        }
