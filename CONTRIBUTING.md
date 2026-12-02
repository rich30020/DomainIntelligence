# Contribuire a Domain Intelligence

Grazie per l'interesse! Questa guida riassume come preparare l'ambiente e quali regole
segue il codice.

## Ambiente di sviluppo

```bash
python -m venv .venv
# Windows: .\.venv\Scripts\Activate.ps1   —   Linux/macOS: source .venv/bin/activate
pip install -e ".[dev]"
```

Prima di aprire una pull request esegui gli stessi controlli della CI:

```bash
ruff check . && ruff format --check .
mypy
pytest --cov
```

Con l'estensione Ruff di VS Code e "Format on Save" il codice resta formattato mentre scrivi.

## Convenzioni

**Lingua**
- Codice, nomi, commenti, docstring e messaggi di log sono **in inglese**.
- I testi mostrati all'utente (interfaccia, messaggi di errore destinati all'utente,
  report) sono **in italiano**.

**Stile e tipi**
- Formattazione e lint con `ruff` (riga massima 100 caratteri).
- Tutte le funzioni di `core`, `modules`, `services`, `models` e `scripts` hanno
  annotazioni di tipo: `mypy` deve passare senza errori.
- Niente `print`: usa `logging.getLogger(__name__)`.
- Cattura eccezioni specifiche. `except Exception` è ammesso solo ai confini che devono
  isolare un errore (un modulo, una fonte, un listener) e deve sempre registrarlo nel log.

**Test**
- Ogni modifica di comportamento ha un test; la copertura minima è l'80%.
- I test non usano la rete: per HTTP usa `httpx.MockTransport`, per il DNS un resolver finto
  (vedi `tests/test_network_sources.py`).
- Il nome del test descrive il comportamento verificato; la docstring si aggiunge solo
  quando spiega qualcosa che il nome non dice.

**Commit**
- Messaggi in stile [Conventional Commits](https://www.conventionalcommits.org/it/):
  `feat:`, `fix:`, `docs:`, `refactor:`, `test:`, `chore:`.

## Estendere l'applicazione

**Nuova fonte di sottodomini**: crea una classe in `modules/sources/` che rispetta il
protocollo `SubdomainSource` (attributo `name`, metodo `search(domain) -> SourceResult`),
estendendo `HttpSource` se usa HTTP, e aggiungila a `SubdomainFinder`. `search` non deve
sollevare eccezioni: gli errori vanno restituiti in `SourceResult.error`.

**Nuovo modulo di analisi**: implementa il protocollo `AnalysisModule` di
`core/scanner_engine.py` (`name` e `run(context, cancellation_event) -> dict`), registralo in
`main.py` e descrivilo in `gui/presentation.py`. Se il modulo contatta direttamente il
bersaglio imposta `requires_active = True`: il motore lo eseguirà solo con autorizzazione
esplicita.

**Nomi di dominio**: usa sempre `core/domain_names.py` per normalizzare e validare.

## Dipendenze e licenze

Le dipendenze si dichiarano solo in `pyproject.toml`. Una nuova libreria deve avere una
licenza compatibile con la MIT: la CI lo verifica generando l'SBOM (vedi
[docs/SBOM.md](docs/SBOM.md)).
