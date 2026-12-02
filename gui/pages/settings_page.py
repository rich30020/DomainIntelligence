"""Settings and About page: theme, local data folders, product and author information."""

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from app_info import APP_NAME, AUTHOR, COPYRIGHT, TAGLINE, VERSION
from app_paths import get_writable_dir
from gui.pages.base import Page
from gui.theme import apply_theme, bind_icon, current
from gui.theme.icons import logo_pixmap
from gui.widgets import Card, icon_button, label


class SettingsPage(Page):
    """Appearance preferences and information about the application."""

    key = "settings"
    title = "Impostazioni"
    subtitle = "Aspetto, dati locali e informazioni sull'applicazione"
    icon = "sliders"

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        columns = QHBoxLayout()
        columns.setSpacing(18)
        left = QVBoxLayout()
        left.setSpacing(18)
        left.addWidget(self._build_appearance_card())
        left.addWidget(self._build_data_card())
        left.addStretch()
        right = QVBoxLayout()
        right.setSpacing(18)
        right.addWidget(self._build_about_card())
        right.addWidget(self._build_responsible_use_card())
        right.addStretch()
        columns.addLayout(left, 1)
        columns.addLayout(right, 1)
        self.content.addLayout(columns)
        self.content.addStretch()

    def _build_appearance_card(self) -> Card:
        card = Card("Aspetto", "Il tema scelto viene ricordato al prossimo avvio")
        row = QHBoxLayout()
        row.setSpacing(10)
        self.theme_buttons = QButtonGroup(self)
        for key, caption, icon_name in (("dark", "Scuro", "moon"), ("light", "Chiaro", "sun")):
            button = icon_button(caption, None, "segment")
            button.setCheckable(True)
            button.setMinimumWidth(130)
            bind_icon(button, icon_name, role="text_secondary", size=16, active_role="accent")
            button.setChecked(current().name == key)
            button.clicked.connect(lambda _=False, name=key: apply_theme(name))
            self.theme_buttons.addButton(button)
            row.addWidget(button)
        row.addStretch()
        card.body.addLayout(row)
        return card

    def _build_data_card(self) -> Card:
        card = Card("Dati locali", "Database, screenshot e log restano su questo computer")
        for caption, folder in (
            ("Database scansioni", "data"),
            ("Screenshot acquisiti", "screenshots"),
            ("Log dell'applicazione", "logs"),
        ):
            path = get_writable_dir(folder)
            row = QHBoxLayout()
            row.setSpacing(10)
            texts = QVBoxLayout()
            texts.setSpacing(2)
            texts.addWidget(label(caption, "moduleTitle"))
            path_label = label(str(path), "muted")
            path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            texts.addWidget(path_label)
            row.addLayout(texts, 1)
            button = icon_button("Apri cartella", "folder")
            button.clicked.connect(
                lambda _=False, target=path: QDesktopServices.openUrl(
                    QUrl.fromLocalFile(str(target))
                )
            )
            row.addWidget(button, 0, Qt.AlignmentFlag.AlignVCenter)
            card.body.addLayout(row)
        return card

    def _build_about_card(self) -> Card:
        card = Card()
        header = QHBoxLayout()
        header.setSpacing(16)
        logo = QLabel()
        logo.setPixmap(logo_pixmap(64))
        logo.setFixedSize(64, 64)
        header.addWidget(logo)
        names = QVBoxLayout()
        names.setSpacing(2)
        names.addWidget(label(APP_NAME, "pageTitle"))
        names.addWidget(label(f"Versione {VERSION}", "muted"))
        names.addWidget(label(TAGLINE, "cardSubtitle"))
        header.addLayout(names, 1)
        card.body.addLayout(header)

        author = QHBoxLayout()
        author.setSpacing(10)
        icon = QLabel()
        icon.setObjectName("metricIcon")
        icon.setFixedSize(38, 38)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bind_icon(icon, "user", role="accent", size=20)
        author.addWidget(icon)
        texts = QVBoxLayout()
        texts.setSpacing(0)
        texts.addWidget(label("Progettato e sviluppato da", "muted"))
        texts.addWidget(label(AUTHOR, "cardTitle"))
        author.addLayout(texts, 1)
        card.body.addLayout(author)

        card.body.addWidget(
            label(
                "Basato su Python, PySide6 (Qt), SQLAlchemy, dnspython, HTTPX, "
                "Pillow/ImageHash e ReportLab.",
                "muted",
                wrap=True,
            )
        )
        card.body.addWidget(label(COPYRIGHT, "muted"))
        return card

    def _build_responsible_use_card(self) -> Card:
        card = Card("Uso responsabile")
        card.body.addWidget(
            label(
                "Domain Intelligence raccoglie informazioni pubbliche per attività di difesa "
                "e protezione del marchio. Le funzioni che contattano direttamente un sito "
                "richiedono un'autorizzazione esplicita per l'host esatto. Verifica sempre che "
                "l'uso sia conforme alle leggi applicabili e ai permessi del titolare del dominio.",
                "bodyText",
                wrap=True,
            )
        )
        card.body.addWidget(
            label(
                "Punteggi e somiglianze sono indicatori tecnici: non costituiscono prova di "
                "attività malevola.",
                "muted",
                wrap=True,
            )
        )
        return card
