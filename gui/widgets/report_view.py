"""Read-only rich-text view whose colours follow the active theme."""

from html import escape

from PySide6.QtWidgets import QTextBrowser, QWidget

from gui.theme import current, on_theme_changed


class ReportView(QTextBrowser):
    """QTextBrowser that renders simple HTML reports and re-styles them on theme change."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("reportView")
        self.setOpenExternalLinks(False)
        self.setMinimumHeight(260)
        self._html = ""
        on_theme_changed(self._restyle)
        self._restyle(current())

    def set_report(self, html: str) -> None:
        self._html = html
        self.setHtml(html)

    def _restyle(self, palette) -> None:
        self.document().setDefaultStyleSheet(
            f"""
            h3 {{ color: {palette.text}; font-size: 11pt; margin: 14px 0 6px 0; }}
            p {{ color: {palette.text_secondary}; margin: 4px 0; }}
            td {{ padding: 5px 14px 5px 0; vertical-align: top; color: {palette.text}; }}
            td.k {{ color: {palette.text_muted}; font-weight: 600; white-space: nowrap; }}
            li {{ color: {palette.text_secondary}; margin-bottom: 4px; }}
            .muted {{ color: {palette.text_muted}; }}
            .ok {{ color: {palette.success}; font-weight: 600; }}
            .warn {{ color: {palette.warning}; font-weight: 600; }}
            .bad {{ color: {palette.danger}; font-weight: 600; }}
            """
        )
        if self._html:
            self.setHtml(self._html)


def key_value_table(rows: list[tuple[str, object]]) -> str:
    """Render ``(label, value)`` pairs as an HTML table with escaped content."""
    cells = "".join(
        f'<tr><td class="k">{escape(str(key))}</td><td>{escape(_text(value))}</td></tr>'
        for key, value in rows
    )
    return f'<table cellspacing="0">{cells}</table>'


def _text(value) -> str:
    if value is None or value == "" or value == []:
        return "—"
    if isinstance(value, (list, tuple, set)):
        return ", ".join(str(item) for item in value) or "—"
    return str(value)
