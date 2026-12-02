"""Results page: summary metrics, per-module tables, risk indicator and exports."""

import json
import logging
from html import escape

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QMessageBox,
    QPlainTextEdit,
    QStackedWidget,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from gui.pages.base import Page
from gui.presentation import (
    RISK_LEVEL,
    SUBDOMAIN_STATUS,
    format_duration,
    format_timestamp,
    module_title,
    scan_status,
)
from gui.widgets import (
    Badge,
    Card,
    Cell,
    DataTable,
    EmptyState,
    FilterableTable,
    MetricCard,
    icon_button,
    label,
)
from gui.widgets.report_view import ReportView, key_value_table
from services.report_export_service import ReportExportService
from services.risk_scoring_service import RiskScoringService

logger = logging.getLogger(__name__)

_IMAGE_MODULES = ("image_hash_analyzer", "image_similarity_analyzer", "logo_detector")


class ResultsPage(Page):
    """Presents the latest scan and lets the user copy or export it."""

    key = "results"
    title = "Risultati"
    subtitle = "Esito dell'ultima scansione eseguita"
    icon = "chart"

    new_scan_requested = Signal()

    def __init__(
        self,
        risk_scoring_service: RiskScoringService | None = None,
        report_export_service: ReportExportService | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.risk_scoring_service = risk_scoring_service or RiskScoringService()
        self.report_export_service = report_export_service or ReportExportService()
        self.last_scan_result = None

        self.stack = QStackedWidget()
        self.content.addWidget(self.stack, 1)

        start = icon_button("Nuova scansione", "radar", "primaryButton")
        start.clicked.connect(self.new_scan_requested.emit)
        self.empty_state = EmptyState(
            "chart",
            "Nessun risultato da mostrare",
            "Avvia una scansione: qui troverai sottodomini, domini simili, "
            "corrispondenze IOC e la valutazione del rischio.",
            start,
        )
        self.stack.addWidget(self.empty_state)

        results = QWidget()
        layout = QVBoxLayout(results)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)
        layout.addWidget(self._build_summary_card())
        layout.addLayout(self._build_metrics())
        layout.addWidget(self._build_tabs_card(), 1)
        self.stack.addWidget(results)
        self.stack.setCurrentWidget(self.empty_state)

    # ------------------------------------------------------------------ UI
    def _build_summary_card(self) -> Card:
        card = Card()
        row = QHBoxLayout()
        row.setSpacing(14)
        texts = QVBoxLayout()
        texts.setSpacing(4)
        title_row = QHBoxLayout()
        title_row.setSpacing(10)
        self.domain_label = label("—", "pageTitle")
        self.status_badge = Badge("—")
        title_row.addWidget(self.domain_label)
        title_row.addWidget(self.status_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        title_row.addStretch()
        texts.addLayout(title_row)
        self.meta_label = label("", "muted")
        self.meta_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        texts.addWidget(self.meta_label)
        row.addLayout(texts, 1)

        self.copy_results_button = icon_button("Copia", "clipboard")
        self.copy_results_button.clicked.connect(self.copy_results)
        self.export_pdf_button = icon_button("Esporta PDF", "download")
        self.export_pdf_button.clicked.connect(self.export_scan_pdf)
        self.export_csv_button = icon_button("Esporta CSV", "download")
        self.export_csv_button.clicked.connect(self.export_scan_csv)
        for button in (self.copy_results_button, self.export_pdf_button, self.export_csv_button):
            button.setEnabled(False)
            row.addWidget(button, 0, Qt.AlignmentFlag.AlignVCenter)
        card.body.addLayout(row)
        return card

    def _build_metrics(self) -> QGridLayout:
        grid = QGridLayout()
        grid.setHorizontalSpacing(14)
        grid.setVerticalSpacing(14)
        definitions = [
            ("modules", "check_circle", "Moduli completati"),
            ("subdomains", "network", "Sottodomini trovati"),
            ("candidates", "layers", "Domini simili generati"),
            ("ioc", "shield", "Corrispondenze IOC"),
            ("risk", "alert", "Indicatore di rischio"),
            ("image_similarity", "compare", "Similarità immagini"),
        ]
        self.metrics: dict[str, MetricCard] = {}
        for index, (key, icon_name, caption) in enumerate(definitions):
            metric = MetricCard(icon_name, caption)
            self.metrics[key] = metric
            grid.addWidget(metric, index // 3, index % 3)
        return grid

    def _build_tabs_card(self) -> Card:
        card = Card()
        card.body.setContentsMargins(18, 8, 18, 18)
        self.results_tabs = QTabWidget()
        self.results_tabs.setDocumentMode(True)
        self.results_tabs.tabBar().setDrawBase(False)

        self.overview_table = DataTable(["Modulo", "Esito", "Dettaglio"])
        self.results_tabs.addTab(_padded(self.overview_table), "Panoramica")

        self.subdomains_view = FilterableTable(
            ["Sottodominio", "Stato", "Indirizzi IP", "Fonti", "Ultima osservazione"],
            "Filtra sottodomini…",
            ("sottodominio", "sottodomini"),
        )
        self.results_tabs.addTab(_padded(self.subdomains_view), "Sottodomini")

        self.similar_view = FilterableTable(
            ["Dominio candidato", "Similarità", "Tipo variante", "RDAP"],
            "Filtra domini simili…",
            ("dominio", "domini"),
        )
        self.results_tabs.addTab(_padded(self.similar_view), "Domini simili")

        self.ioc_view = FilterableTable(
            ["Indicatore", "Tipo", "Fonte", "Confidenza"],
            "Filtra indicatori…",
            ("corrispondenza", "corrispondenze"),
        )
        self.results_tabs.addTab(_padded(self.ioc_view), "Threat intelligence")

        self.results_tabs.addTab(_padded(self._build_risk_panel()), "Rischio")

        self.domain_details = ReportView()
        self.results_tabs.addTab(_padded(self.domain_details), "RDAP e DNS")

        self.images_details = QPlainTextEdit()
        self.images_details.setObjectName("codeView")
        self.images_details.setReadOnly(True)
        self.results_tabs.addTab(_padded(self.images_details), "Immagini")

        self.results_output = QPlainTextEdit()
        self.results_output.setObjectName("codeView")
        self.results_output.setReadOnly(True)
        self.results_output.setMinimumHeight(320)
        self.results_tabs.addTab(_padded(self.results_output), "JSON")

        card.body.addWidget(self.results_tabs)
        return card

    def _build_risk_panel(self) -> QWidget:
        panel = QWidget()
        layout = QHBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(18)

        score_box = QFrame()
        score_box.setObjectName("riskScore")
        score_box.setFixedWidth(240)
        score_layout = QVBoxLayout(score_box)
        score_layout.setContentsMargins(20, 20, 20, 20)
        score_layout.setSpacing(6)
        score_layout.addWidget(label("PUNTEGGIO IOC", "fieldLabel"))
        self.risk_value = label("—", "riskValue")
        score_layout.addWidget(self.risk_value)
        self.risk_badge = Badge("Non valutabile")
        score_layout.addWidget(self.risk_badge)
        self.risk_label = label("", "riskLabel", wrap=True)
        score_layout.addWidget(self.risk_label)
        score_layout.addStretch()
        score_layout.addWidget(
            label(
                "Indicatore basato sulla confidenza delle fonti IOC: "
                "non è una probabilità di attività malevola.",
                "muted",
                wrap=True,
            )
        )
        layout.addWidget(score_box)

        self.risk_details = ReportView()
        layout.addWidget(self.risk_details, 1)
        return panel

    # ------------------------------------------------------------- display
    def show_result(self, result) -> None:
        """Render a ScanResult in every view and enable the export actions."""
        self.last_scan_result = result
        self.stack.setCurrentIndex(1)
        for button in (self.copy_results_button, self.export_pdf_button, self.export_csv_button):
            button.setEnabled(True)

        status_text, tone = scan_status(result.status)
        self.domain_label.setText(result.domain)
        self.status_badge.set_state(status_text.upper(), tone)
        self.meta_label.setText(
            f"Avviata {format_timestamp(result.started_at)}   ·   "
            f"Durata {format_duration(result.started_at, result.completed_at)}   ·   "
            f"ID {result.scan_id}"
        )

        self._populate_tables(result)
        self._populate_risk(result)
        self.results_output.setPlainText(self.format_scan_result(result))
        self.results_tabs.setCurrentIndex(0)

    def _populate_tables(self, result) -> None:
        overview, subdomains, similar, iocs = [], [], [], []
        domain_html, images = [], []
        counts = {"subdomains": 0, "resolved": 0, "candidates": 0, "ioc": 0, "ioc_sources": set()}
        image_similarity = None
        module_results = getattr(result, "results", []) or []

        if result.status == "failed" and result.error:
            domain_html.append(f'<p class="bad">{escape(result.error)}</p>')

        for item in module_results:
            data = item.data if isinstance(item.data, dict) else {}
            name = item.module_name
            detail = item.error or ""
            outcome = Cell("Completato", "success") if item.success else Cell("Errore", "danger")

            if name == "domain_scanner":
                rdap = data.get("rdap", {}) or {}
                dns_data = data.get("dns", {}) or {}
                records = dns_data.get("records", {}) or {}
                dns_errors = dns_data.get("errors", {}) or {}
                domain_html.append("<h3>Registrazione (RDAP)</h3>")
                domain_html.append(
                    key_value_table(
                        [
                            ("Dominio", data.get("domain", result.domain)),
                            ("Stato RDAP", rdap.get("status", "non disponibile")),
                            ("Registrar", self._extract_registrar(rdap)),
                            ("Nameserver", rdap.get("nameservers", [])),
                            ("Certificato TLS", (data.get("certificate", {}) or {}).get("status")),
                        ]
                    )
                )
                domain_html.append("<h3>Record DNS</h3>")
                domain_html.append(
                    key_value_table(
                        [
                            (record, records.get(record, []))
                            if record not in dns_errors
                            else (record, f"non verificabile ({dns_errors[record]})")
                            for record in _DNS_RECORDS
                        ]
                    )
                )
                detail = (
                    f"RDAP {rdap.get('status', '—')} · "
                    f"{sum(1 for values in records.values() if values)} tipi di record DNS"
                )

            elif name == "subdomain_finder":
                for entry in data.get("subdomains", []) or []:
                    status_text, status_tone = SUBDOMAIN_STATUS.get(
                        entry.get("status"), (entry.get("status") or "—", "muted")
                    )
                    counts["resolved"] += entry.get("status") == "resolved"
                    subdomains.append(
                        [
                            Cell(entry.get("hostname", "—"), bold=True),
                            Cell(status_text, status_tone),
                            ", ".join(entry.get("ip_addresses", []) or []),
                            ", ".join(entry.get("sources", []) or []),
                            format_timestamp(entry.get("last_seen")),
                        ]
                    )
                counts["subdomains"] = data.get("total_discovered", len(subdomains))
                failures = [
                    source
                    for source in data.get("sources", []) or []
                    if not source.get("success", False)
                ]
                if failures:
                    domain_html.append("<h3>Fonti sottodomini non disponibili</h3><ul>")
                    domain_html.extend(
                        f"<li><b>{escape(str(source.get('source')))}</b>: "
                        f"{escape(str(source.get('error')))}</li>"
                        for source in failures
                    )
                    domain_html.append("</ul>")
                detail = f"{counts['subdomains']} sottodomini · {len(failures)} fonti con errore"
                if failures and item.success:
                    outcome = Cell("Parziale", "warning")

            elif name == "similar_domain_analyzer":
                for entry in data.get("results", []) or []:
                    score = entry.get("similarity_score")
                    tone = (
                        "danger"
                        if isinstance(score, (int, float)) and score >= 85
                        else "warning"
                        if isinstance(score, (int, float)) and score >= 70
                        else None
                    )
                    similar.append(
                        [
                            Cell(entry.get("domain", "—"), bold=True),
                            Cell(f"{score}%" if score is not None else "—", tone),
                            entry.get("reason", "—"),
                            entry.get("rdap_status", "—"),
                        ]
                    )
                counts["candidates"] = data.get("total_generated", data.get("total_analyzed", 0))
                detail = (
                    f"{data.get('total_generated', 0)} candidati · "
                    f"{data.get('total_analyzed', 0)} analizzati · "
                    f"limite RDAP {data.get('rdap_lookup_limit', '—')}"
                )

            elif name == "threat_intel_analyzer":
                for domain_result in data.get("results", []) or []:
                    for match in domain_result.get("matches", []) or []:
                        counts["ioc_sources"].add(match.get("source"))
                        iocs.append(
                            [
                                Cell(match.get("indicator", "—"), "danger", bold=True),
                                match.get("type", match.get("indicator_type", "—")),
                                match.get("source", "—"),
                                match.get("confidence", "—"),
                            ]
                        )
                counts["ioc"] = data.get("total_matches", len(iocs))
                detail = (
                    f"{data.get('total_matches', 0)} corrispondenze su "
                    f"{data.get('total_analyzed', 0)} elementi analizzati"
                )

            elif name in _IMAGE_MODULES:
                images.append(
                    f"# {module_title(name)}\n"
                    + json.dumps(data, indent=2, ensure_ascii=False, default=str)
                )
                if name == "image_similarity_analyzer":
                    image_similarity = (data.get("comparison", {}) or {}).get("similarity_score")
                    detail = (
                        f"Similarità {image_similarity}%"
                        if image_similarity is not None
                        else "Confronto non disponibile"
                    )
                elif name == "image_hash_analyzer":
                    detail = (
                        f"Immagine {(data.get('image_analysis', {}) or {}).get('filename', '—')}"
                    )
                else:
                    logo = data.get("logo_analysis", {}) or {}
                    detail = (
                        "Possibile logo (euristica sul nome file)"
                        if logo.get("possible_logo")
                        else "Nessuna parola chiave nel nome file"
                    )

            if data.get("skipped"):
                outcome = Cell("Saltato", "muted")
                detail = data.get("message", detail)

            overview.append([Cell(module_title(name), bold=True), outcome, detail or "—"])

        self.overview_table.set_rows(overview)
        self.subdomains_view.set_rows(subdomains, f"{counts['resolved']} risolti")
        self.similar_view.set_rows(similar)
        self.ioc_view.set_rows(iocs)
        self.domain_details.set_report(
            "".join(domain_html) or '<p class="muted">Nessun dato RDAP/DNS in questa scansione.</p>'
        )
        self.images_details.setPlainText(
            "\n\n".join(images) if images else "Nessun modulo immagini eseguito."
        )

        successful = sum(1 for item in module_results if item.success)
        self.metrics["modules"].set_value(
            f"{successful}/{len(module_results)}",
            "tutti riusciti" if module_results and successful == len(module_results) else "",
        )
        self.metrics["subdomains"].set_value(
            str(counts["subdomains"]), f"{counts['resolved']} con record DNS attivi"
        )
        self.metrics["candidates"].set_value(str(counts["candidates"]))
        sources = len(counts["ioc_sources"] - {None})
        self.metrics["ioc"].set_value(
            str(counts["ioc"]), f"da {sources} fonti" if sources else "nessuna fonte"
        )
        self.metrics["image_similarity"].set_value(
            f"{image_similarity}%" if image_similarity is not None else "—"
        )

    def _populate_risk(self, result) -> None:
        try:
            assessment = self.risk_scoring_service.calculate(result)
        except Exception as exc:
            logger.exception("Risk scoring failed for scan %s", result.scan_id)
            self.risk_value.setText("—")
            self.risk_badge.set_state("Non disponibile", "neutral")
            self.risk_details.set_report(
                f'<p class="bad">Valutazione non disponibile: {escape(str(exc))}</p>'
            )
            self.metrics["risk"].set_value("—", "non disponibile")
            return

        score = assessment.get("score")
        level_text, tone = RISK_LEVEL.get(
            assessment.get("level", "non_valutabile"), ("Non valutabile", "neutral")
        )
        self.risk_value.setText(f"{score}" if score is not None else "N/V")
        self.risk_badge.set_state(level_text.upper(), tone)
        self.risk_label.setText(assessment.get("label", ""))
        self.metrics["risk"].set_value(
            f"{score}/100" if score is not None else "N/V", level_text.lower()
        )

        parts = [
            "<h3>Interpretazione</h3>",
            f"<p>{escape(assessment.get('explanation', 'Nessuna spiegazione disponibile.'))}</p>",
            "<h3>Evidenze</h3>",
        ]
        evidence = assessment.get("evidence", []) or []
        if evidence:
            parts.append("<ul>")
            for item in evidence:
                parts.append(
                    f"<li><b>{escape(str(item.get('indicator', '—')))}</b> "
                    f"({escape(str(item.get('indicator_type', '—')))}) — "
                    f"fonte {escape(str(item.get('source', '—')))}, "
                    f"confidenza {escape(str(item.get('confidence', '—')))}/100</li>"
                )
            parts.append("</ul>")
        else:
            parts.append('<p class="muted">Nessuna corrispondenza IOC utilizzabile.</p>')

        warnings = assessment.get("warnings", []) or []
        if warnings:
            parts.append("<h3>Avvertenze</h3><ul>")
            parts.extend(f"<li>{escape(str(warning))}</li>" for warning in warnings)
            parts.append("</ul>")

        method = assessment.get("method", {}) or {}
        parts.append("<h3>Metodo</h3>")
        parts.append(
            key_value_table(
                [
                    ("Nome", f"{method.get('name', '—')} (v{method.get('version', '—')})"),
                    ("Formula", method.get("formula")),
                    ("Stato verifica", str(assessment.get("status", "—")).replace("_", " ")),
                ]
            )
        )
        parts.append(
            '<p class="muted">L\'assenza di corrispondenze IOC non dimostra che il dominio sia '
            "sicuro. Somiglianza del nome, DNS, registrazione e TLS non sono usati da soli come "
            "prova di attività malevola.</p>"
        )
        self.risk_details.set_report("".join(parts))

    @staticmethod
    def _extract_registrar(rdap) -> str:
        """Extract a readable registrar name from an RDAP vCard payload."""
        registrar_data = rdap.get("registrar", [])
        try:
            for entry in registrar_data[1]:
                if len(entry) >= 4 and entry[0] == "fn":
                    return entry[3]
        except (IndexError, TypeError):
            pass
        return "—"

    @staticmethod
    def format_scan_result(result) -> str:
        """Convert a structured scan result into readable, copyable text."""
        lines = [
            f"Dominio: {result.domain}",
            f"Stato: {result.status}",
            f"ID scansione: {result.scan_id}",
        ]
        if getattr(result, "error", None):
            lines.append(f"Errore: {result.error}")
        lines += ["", "RISULTATI MODULI", "----------------"]
        for item in result.results:
            lines.append(f"\nModulo: {item.module_name}")
            lines.append(f"Successo: {item.success}")
            if item.error:
                lines.append(f"Errore: {item.error}")
            if item.data is not None:
                lines.append(json.dumps(item.data, indent=2, ensure_ascii=False, default=str))
        return "\n".join(lines)

    # ------------------------------------------------------------- actions
    def copy_results(self) -> None:
        text = self.results_output.toPlainText()
        if not text:
            self.status_message.emit("Non ci sono risultati da copiare.")
            return
        QApplication.clipboard().setText(text)
        self.status_message.emit("Risultati copiati negli appunti.")

    def export_scan_pdf(self) -> None:
        self._export(
            "pdf", "Esporta report PDF", "File PDF (*.pdf)", self.report_export_service.export_pdf
        )

    def export_scan_csv(self) -> None:
        self._export(
            "csv",
            "Esporta risultati CSV",
            "File CSV (*.csv)",
            self.report_export_service.export_csv,
        )

    def _export(self, extension: str, caption: str, file_filter: str, exporter) -> None:
        if self.last_scan_result is None:
            QMessageBox.information(self, caption, "Non ci sono risultati da esportare.")
            return
        default_name = f"domain_intelligence_{self.last_scan_result.domain}.{extension}"
        path, _ = QFileDialog.getSaveFileName(self, caption, default_name, file_filter)
        if not path:
            return
        if not path.lower().endswith(f".{extension}"):
            path += f".{extension}"
        try:
            exporter(self.last_scan_result, path)
        except Exception as exc:
            logger.exception("Export to %s failed", path)
            QMessageBox.critical(self, "Esportazione non riuscita", str(exc))
            return
        self.status_message.emit(f"File {extension.upper()} salvato: {path}")
        QMessageBox.information(self, "Esportazione completata", f"File creato:\n{path}")


_DNS_RECORDS = ("A", "AAAA", "MX", "NS", "TXT", "CNAME", "SOA")


def _padded(widget: QWidget) -> QWidget:
    """Wrap a tab body with the spacing used under the tab bar."""
    container = QWidget()
    layout = QVBoxLayout(container)
    layout.setContentsMargins(0, 14, 0, 0)
    layout.addWidget(widget)
    return container
