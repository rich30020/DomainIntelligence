"""Dialog showing a stored scan: modules, findings and the raw data as a tree."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from gui.presentation import format_duration, format_timestamp, module_title, scan_status
from gui.widgets import Badge, Cell, DataTable, icon_button, label


class ScanDetailsDialog(QDialog):
    """Read-only view of one scan returned by ``DatabaseService.get_scan_details``."""

    def __init__(self, details: dict, parent: QWidget | None = None):
        super().__init__(parent)
        self.setWindowTitle(f"Dettagli scansione — {details.get('domain', '')}")
        self.resize(980, 680)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(14)

        header = QHBoxLayout()
        header.setSpacing(10)
        header.addWidget(label(details.get("domain", "—"), "pageTitle"))
        status_text, tone = scan_status(details.get("status"))
        header.addWidget(Badge(status_text.upper(), tone), 0, Qt.AlignmentFlag.AlignVCenter)
        header.addStretch()
        layout.addLayout(header)

        modules = details.get("modules", []) or []
        findings = details.get("findings", []) or []
        started, completed = details.get("started_at"), details.get("completed_at")
        meta = label(
            f"Avviata {format_timestamp(started)}   ·   "
            f"Durata {format_duration(started, completed)}   ·   "
            f"{len(modules)} moduli   ·   {len(findings)} evidenze   ·   "
            f"ID {details.get('scan_id', '—')}",
            "muted",
        )
        meta.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(meta)

        tabs = QTabWidget()
        tabs.setDocumentMode(True)
        tabs.tabBar().setDrawBase(False)

        modules_table = DataTable(["Modulo", "Esito", "Errore"])
        modules_table.set_rows(
            [
                [
                    Cell(module_title(item.get("module_name", "")), bold=True),
                    Cell("Completato", "success")
                    if item.get("success")
                    else Cell("Errore", "danger"),
                    item.get("error") or "—",
                ]
                for item in modules
            ]
        )
        tabs.addTab(modules_table, f"Moduli ({len(modules)})")

        findings_table = DataTable(["Tipo", "Indicatore", "Livello", "Punteggio", "Fonte"])
        findings_table.set_rows(
            [
                [
                    _FINDING_TYPES.get(item.get("finding_type"), item.get("finding_type")),
                    Cell(item.get("indicator") or "—", bold=True),
                    item.get("level"),
                    item.get("score"),
                    item.get("source"),
                ]
                for item in findings
            ]
        )
        tabs.addTab(findings_table, f"Evidenze ({len(findings)})")

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["CHIAVE", "VALORE"])
        self.tree.setColumnWidth(0, 300)
        self.tree.setAlternatingRowColors(True)
        _fill_tree(self.tree.invisibleRootItem(), details)
        self.tree.expandToDepth(0)
        tabs.addTab(self.tree, "Dati completi")

        layout.addWidget(tabs, 1)

        footer = QHBoxLayout()
        footer.addStretch()
        close = icon_button("Chiudi", None, "primaryButton")
        close.clicked.connect(self.accept)
        footer.addWidget(close)
        layout.addLayout(footer)


_FINDING_TYPES = {
    "subdomain": "Sottodominio",
    "similar_domain": "Dominio simile",
    "threat_intel_match": "Corrispondenza IOC",
    "website_comparison": "Confronto sito",
}


def _fill_tree(parent: QTreeWidgetItem, value, limit: int = 2000) -> None:
    """Add nested dictionaries and lists as expandable tree rows."""
    if isinstance(value, dict):
        items = list(value.items())
    elif isinstance(value, list):
        items = [(f"[{index}]", item) for index, item in enumerate(value)]
    else:
        return
    for key, child in items[:limit]:
        node = QTreeWidgetItem(parent, [str(key), _preview(child)])
        _fill_tree(node, child, limit)
    if len(items) > limit:
        QTreeWidgetItem(parent, ["…", f"altri {len(items) - limit} elementi"])


def _preview(value) -> str:
    if isinstance(value, dict):
        return f"{{{len(value)} campi}}"
    if isinstance(value, list):
        return f"[{len(value)} elementi]"
    if value is None:
        return "—"
    return str(value)
