# Avvisi sui componenti di terze parti

Domain Intelligence 1.0.0 è distribuito con licenza MIT (vedi `LICENSE`).
L'applicazione include i componenti open source elencati qui sotto, ciascuno con
la propria licenza. L'elenco è generato automaticamente dall'SBOM (CycloneDX)
il 2026-12-02: la versione aggiornata è allegata a ogni release.

| Componente | Versione | Licenza (SPDX) |
|---|---|---|
| anyio | 4.16.0 | MIT |
| beautifulsoup4 | 4.15.0 | MIT |
| certifi | 2026.11.20 | MPL-2.0 |
| charset-normalizer | 3.5.3 | MIT |
| dnspython | 2.9.2 | ISC |
| greenlet | 3.5.6 | MIT AND PSF-2.0 |
| h11 | 0.16.0 | MIT |
| httpcore | 1.0.9 | BSD-3-Clause |
| httpx | 0.29.0 | BSD-3-Clause |
| idna | 3.20 | BSD-3-Clause |
| ImageHash | 4.3.2 | BSD-2-Clause |
| numpy | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| pillow | 13.0.0 | MIT-CMU |
| playwright | 1.65.3 | Apache-2.0 |
| PySide6_Essentials | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only |
| PyWavelets | 1.10.0 | MIT AND BSD-3-Clause |
| reportlab | 5.1.3 | BSD-3-Clause |
| scipy | 1.18.1 | BSD-3-Clause |
| shiboken6 | 6.12.1 | LGPL-3.0-only OR GPL-2.0-only OR GPL-3.0-only |
| soupsieve | 4.1.4 | MIT |
| SQLAlchemy | 2.1.9 | MIT |
| typing_extensions | 4.16.0 | PSF-2.0 |

## Obblighi delle licenze copyleft deboli

- **LGPL-3.0-only**: Qt for Python (PySide6) è distribuito con licenza LGPL-3.0. L'applicazione usa le librerie Qt tramite collegamento dinamico: nella build Windows ('onedir') i file Qt sono separati dall'eseguibile e possono essere sostituiti con versioni compatibili. Il codice sorgente di Qt e PySide6 è disponibile su https://download.qt.io e https://code.qt.io/cgit/pyside/pyside-setup.git.

- **MPL-2.0**: certifi è distribuito con licenza MPL-2.0 senza modifiche; il codice sorgente è disponibile su https://github.com/certifi/python-certifi.

I testi completi delle licenze sono inclusi nei pacchetti dei rispettivi componenti
(cartelle `*.dist-info/licenses`) e sono consultabili sui siti dei progetti.
