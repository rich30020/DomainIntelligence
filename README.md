# Domain Intelligence

[![CI](https://github.com/rich30020/DomainIntelligence/actions/workflows/ci.yml/badge.svg)](https://github.com/rich30020/DomainIntelligence/actions/workflows/ci.yml)
[![Licenza: MIT](https://img.shields.io/badge/licenza-MIT-green.svg)](LICENSE)
[![SBOM: CycloneDX](https://img.shields.io/badge/SBOM-CycloneDX%201.6-blue.svg)](docs/SBOM.md)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)

Applicazione desktop open source per **enumerazione di domini**, **brand protection** e
**threat intelligence**, basata su fonti pubbliche e controlli passivi.

Sviluppata da **Mestre Riccardo**.

![Risultati di una scansione](docs/images/results.png)

## Funzionalità

- **Sottodomini** da Certificate Transparency (crt.sh), HackerTarget e AlienVault OTX,
  deduplicati e verificati via DNS in parallelo.
- **Registrazione e DNS**: dati RDAP e record A, AAAA, MX, NS, TXT, CNAME, SOA.
- **Domini simili** (typosquatting e lookalike) con punteggio di somiglianza e stato RDAP.
- **Threat intelligence** locale: confronto con indicatori di compromissione (IOC) da file CSV
  e indicatore di rischio trasparente.
- **Screenshot e confronto visivo** di siti autorizzati, in un browser isolato.
- **Monitoraggio programmato** di domini con scansioni ricorrenti.
- **Report** esportabili in PDF e CSV, cronologia salvata in locale (SQLite).
- Interfaccia con tema scuro e chiaro, avanzamento per modulo e annullamento della scansione.

| Nuova scansione | Tema chiaro |
|---|---|
| ![Nuova scansione](docs/images/scan.png) | ![Tema chiaro](docs/images/light.png) |

## Installazione

Serve **Python 3.11 o successivo**.

**Windows (PowerShell)**

```powershell
git clone https://github.com/rich30020/DomainIntelligence.git
cd DomainIntelligence
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[screenshots]"
python main.py
```

**Linux / macOS**

```bash
git clone https://github.com/rich30020/DomainIntelligence.git
cd DomainIntelligence
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[screenshots]"
python main.py
```

Per gli screenshot dei siti installa anche il browser: `python -m playwright install chromium`.

Su Windows puoi creare l'eseguibile con `.\build_exe.ps1`: il risultato è in
`dist\DomainIntelligence\`. Ogni [release](https://github.com/rich30020/DomainIntelligence/releases)
contiene anche l'eseguibile già pronto, l'SBOM e gli avvisi di licenza.

## Uso responsabile

Domain Intelligence è pensato per attività difensive: inventario della propria superficie
esposta, protezione del marchio e verifica di indicatori noti.

- Le scansioni sono **passive** per impostazione predefinita: usano fonti pubbliche e
  non contattano direttamente il dominio analizzato.
- Le funzioni che contattano un sito (screenshot, confronto siti) richiedono
  un'**autorizzazione esplicita per l'host esatto**, bloccano indirizzi non pubblici e
  non effettuano login né invio di form.
- Punteggi e somiglianze sono **indicatori tecnici**, non prove di attività malevola.

Usa il software nel rispetto delle leggi applicabili e dei permessi del titolare del dominio.

## Sviluppo

```bash
pip install -e ".[dev]"
pytest --cov          # test e copertura (minimo 80%)
ruff check . && ruff format --check .
mypy                  # controllo dei tipi
```

La CI su GitHub esegue gli stessi controlli a ogni push e pull request, i test anche su
Windows. Le regole per contribuire sono in [CONTRIBUTING.md](CONTRIBUTING.md).
L'architettura del codice è descritta in [docs/CODE_ARCHITECTURE.md](docs/CODE_ARCHITECTURE.md).

```
core/       motore di scansione, ambito autorizzato, nomi di dominio, eventi
modules/    moduli di analisi e fonti pubbliche (modules/sources)
services/   database, RDAP, report, rischio, screenshot, pianificazioni
gui/        interfaccia PySide6: pagine, componenti, tema
scripts/    strumenti di progetto (verifica licenze dell'SBOM)
tests/      suite pytest
```

## Licenza e SBOM

Il codice è distribuito con [licenza MIT](LICENSE). © 2026 Mestre Riccardo.

Il progetto pubblica una **Software Bill of Materials** in formato CycloneDX: l'elenco
completo dei componenti di terze parti, con versioni e licenze. La CI verifica a ogni
modifica che tutte le licenze siano compatibili con la MIT. Dettagli in
[docs/SBOM.md](docs/SBOM.md); l'elenco dei componenti è in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

Per segnalare una vulnerabilità segui [SECURITY.md](SECURITY.md).
