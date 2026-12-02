# SBOM — Software Bill of Materials

Una **SBOM** (*Software Bill of Materials*, in italiano "distinta base del software") è
l'elenco completo dei componenti di terze parti contenuti in un software, con versione,
licenza e identificativo univoco di ciascuno. Serve a:

- sapere **cosa contiene** il software che si distribuisce;
- verificare che le **licenze** dei componenti permettano di distribuirlo come open source;
- controllare rapidamente se una **vulnerabilità** appena pubblicata riguarda il progetto.

Domain Intelligence pubblica la propria SBOM nel formato **CycloneDX 1.6** (standard OWASP,
file JSON).

## Dove si trova

| Dove | Cosa |
|---|---|
| Ogni **release** su GitHub | `domain-intelligence.cdx.json` e `THIRD_PARTY_NOTICES.md` della versione rilasciata |
| Ogni esecuzione della **CI** | artefatto `sbom` scaricabile dalla pagina del workflow |
| Nel repository | [`THIRD_PARTY_NOTICES.md`](../THIRD_PARTY_NOTICES.md), riepilogo leggibile di componenti e licenze |

## Cosa contiene

Solo i componenti che finiscono nell'applicazione: le dipendenze dichiarate in
`pyproject.toml` (più Playwright, usato per gli screenshot) e tutte le loro dipendenze
indirette. Gli strumenti di sviluppo (pytest, ruff, mypy, PyInstaller) sono esclusi:
la SBOM viene generata da un ambiente Python pulito in cui è installato solo il runtime.

## Politica sulle licenze

Il progetto è distribuito con licenza **MIT**. Lo script
[`scripts/license_policy.py`](../scripts/license_policy.py) legge la SBOM e fa fallire la CI
se un componente ha una licenza non compatibile o non dichiarata.

| Ammesse | Motivo |
|---|---|
| MIT, MIT-CMU, BSD-2-Clause, BSD-3-Clause, 0BSD, ISC, Apache-2.0, PSF-2.0, Zlib, HPND, CC0-1.0, Unlicense | Permissive: richiedono solo di conservare copyright e testo della licenza |
| LGPL-3.0 | Copyleft debole: ammessa con collegamento dinamico (Qt/PySide6) |
| MPL-2.0 | Copyleft debole a livello di file: ammessa se il componente non è modificato (certifi) |

Sono escluse GPL, AGPL e licenze sconosciute: imporrebbero condizioni incompatibili con la
distribuzione MIT. Quando un pacchetto non dichiara la licenza in forma leggibile dalla
macchina, la si verifica a mano e la si registra in `OVERRIDES`, indicando la fonte.

### Obblighi rispettati nella distribuzione

- **Testi di licenza**: l'eseguibile Windows include `LICENSE`, `THIRD_PARTY_NOTICES.md` e la
  cartella `*.dist-info` di ogni componente, con i rispettivi file di licenza.
- **Qt / PySide6 (LGPL-3.0)**: la build "onedir" tiene le librerie Qt come file separati,
  sostituibili dall'utente. Il codice sorgente di Qt e PySide6 è pubblico.
- **certifi (MPL-2.0)**: distribuito senza modifiche, con link al codice sorgente.

## Generarla in locale

```powershell
pip install -e ".[dev]"
python -m venv --without-pip .runtime
python -m pip --python .runtime\Scripts\python.exe install ".[screenshots]"
cyclonedx-py environment .runtime\Scripts\python.exe --pyproject pyproject.toml `
    --output-reproducible --of JSON -o sbom\domain-intelligence.cdx.json
python scripts\license_policy.py sbom\domain-intelligence.cdx.json --set-version 1.0.0 `
    --notices THIRD_PARTY_NOTICES.md
```

Su Linux e macOS sostituisci `.runtime\Scripts\python.exe` con `.runtime/bin/python`.

## Usarla per le vulnerabilità

Il file CycloneDX si può caricare in strumenti come
[OWASP Dependency-Track](https://dependencytrack.org/) o analizzare con
[Grype](https://github.com/anchore/grype) (`grype sbom:domain-intelligence.cdx.json`) per sapere
se un componente ha vulnerabilità note.
