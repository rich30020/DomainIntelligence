# Domain Intelligence — Code Architecture

This guide complements the inline comments and docstrings in the Python source. It explains how the main application layers cooperate and clarifies the security boundaries that are easy to miss when reading individual functions.

## 1. Application startup

`main.py` is the composition root:

1. Qt creates the application object.
2. The local threat-intelligence store is initialized and the bundled sample IOC CSV is imported when it exists.
3. `create_scanner_engine()` creates the central `ScannerEngine` and registers the analysis modules.
4. A shared `DatabaseService` is created for scan history and scheduled-scan persistence.
5. `ScheduledScanManager` is connected to the same scanner and database services.
6. `MainWindow` receives these services and builds the user interface.
7. On application shutdown, scheduled work is stopped before the database engine is closed.

The GUI, manual scans, and scheduled scans therefore use the same module registry and persistence layer.

## 2. Scan request and execution lifecycle

The core scan data flow is:

`ScanRequest → ScannerEngine.run_scan() → ScanContext → Analysis modules → ModuleResult[] → ScanResult`

- **ScanRequest** carries the target domain, the declared `ScanScope`, the selected module names, and optional metadata.
- **ScanScope** states whether the run is passive or explicitly authorized and records the exact hostnames approved for active checks.
- **ScanContext** gives every module the same scan identifier, normalized domain, scope, start time, and metadata.
- **ModuleResult** records one module's success, returned data, error, and completion time.
- **ScanResult** aggregates all module outcomes and the overall scan status; `error` explains a rejected scan.
- **AnalysisModule** is the protocol every module implements: a `name` and `run(context, cancellation_event) -> dict`. The returned data must be JSON-serializable because it is stored and exported.

The engine normalizes and validates the domain before executing modules, using `core/domain_names.py` — the single source of truth for hostname rules (IDNA conversion, label syntax, subdomain boundaries) shared by the scope, the modules, the IOC store and the scheduler. Internationalized names such as `café.it` are scanned in their ASCII (`xn--`) form. The requested domain must match the scope root domain exactly, and the scope is validated before constructing the shared context. A missing module is recorded as an unsuccessful module result. Exceptions raised by one module are isolated and recorded so later modules can continue.

Cancellation is cooperative. The engine checks the cancellation event between modules and after a module returns. A long-running module should also inspect the same event during its own work.

## 3. Scope and authorization boundary

`ScopeManager` provides the central scope checks:

- Passive collection is the default mode for public-data sources.
- A module that declares `requires_active = True` is not run unless the scan scope is in authorized mode and the exact target hostname appears in `authorized_domains`.
- Authorization is exact-host based. Similarity to an authorized brand or domain does not grant authorization to another hostname.

The scope check is an application control. Operators must still ensure that their use of the application complies with applicable law, contracts, and the permissions granted by the asset owner.

## 4. Analysis modules and source adapters

The `modules/` package contains focused analyzers rather than one monolithic scanner:

- **DomainScanner** collects registration, DNS, and certificate metadata.
- **SubdomainFinder** combines Certificate Transparency, HackerTarget, and OTX observations, then normalizes, deduplicates, and verifies DNS records.
- **SimilarDomainAnalyzer** generates lookalike candidates and enriches a bounded set using public RDAP information.
- **ThreatIntelAnalyzer** compares domain indicators against the locally loaded IOC store.
- **WebsiteCloneAnalyzer** fetches and compares website metadata for explicitly authorized targets.
- **ImageHashAnalyzer** and **ImageSimilarityAnalyzer** calculate and compare perceptual hashes for local image files.
- **LogoDetector** is a filename-keyword heuristic; it does not perform visual logo recognition.
- **ScreenshotVisualAnalyzer** compares local screenshots using perceptual image fingerprints.

The `modules/sources/` package contains adapters for external public-data providers. Every adapter implements the `SubdomainSource` protocol and returns a `SourceResult` holding `HostObservation` records or the reason the query failed; adapters never raise. HTTP adapters extend `HttpSource`, which accepts an `httpx` transport so tests can simulate responses without network access. Provider errors and rate limits should be treated as source-availability limitations, not as proof that a domain is benign or malicious.

`SubdomainFinder` queries the sources concurrently and resolves the discovered hostnames with a bounded thread pool (20 lookups at a time), keeping the result order deterministic and checking the cancellation event before each lookup. DNS results distinguish `resolved`, `unresolved` (name or record absent) and `unknown` (the resolver did not answer); `DNSAnalyzer` reports unanswered record types in `errors`.

## 5. Threat intelligence and risk indicator

`ThreatIntelStore` imports CSV records, validates supported indicator types, normalizes values, and retains source provenance. Duplicate rows are collapsed only when indicator, type, and source all match.

`ThreatIntelAnalyzer` performs local comparisons and reports matches with their source and confidence values. It does not visit target websites or issue network requests.

`RiskScoringService` uses only IOC matches returned by the Threat Intelligence module. It uses the highest reported IOC confidence as the base and adds a small bounded bonus for additional distinct sources.

Important interpretation rules:

- No IOC match means **not evaluable**, not safe.
- A score is a source-confidence indicator, not a probability of maliciousness.
- Similar-domain scores, DNS presence, registration data, valid TLS, and source errors are not treated as proof of malicious activity.

## 6. Website and screenshot safety controls

The website analysis path is guarded by explicit authorization and network restrictions.

- Website fetching uses HTTPS and validates DNS answers as globally routable addresses.
- The HTTPS connection is pinned to a validated IP while retaining hostname SNI and certificate verification.
- Redirects are rejected and response bodies are capped.
- Screenshot capture requires HTTPS, an exact hostname allowlist, and public IP resolution.
- Chromium requests are restricted to approved hosts and pinned to validated addresses.
- The screenshot service does not submit credentials, fill forms, or interact with page controls.

These controls reduce common request-forgery and DNS-rebinding risks. They do not constitute a complete security certification or replace a review of the runtime environment.

## 7. Graphical interface

The interface is split into small packages:

| Package | Responsibility |
|---|---|
| `gui/theme/` | Colour palettes (dark and light), the generated Qt stylesheet, SVG icons and runtime theme switching. Widgets never hard-code colours. |
| `gui/widgets/` | Reusable components: sidebar, cards, badges, banners, metric cards, toggle switch, module cards, filterable data tables and themed report views. |
| `gui/pages/` | One page per sidebar entry (new scan, results, history, schedules, screenshots, settings). Each page owns its widgets and its page-specific actions. |
| `gui/presentation.py` | Module catalogue (display names, icons, groups) and formatting of statuses, dates and durations. |
| `gui/main_window.py` | Navigation shell and cross-page workflow: runs scans, saves results, updates results and history. |

`main.py` applies the saved theme before the window is created; the choice is stored with `QSettings`.

### Threading and progress

Long-running scan operations are handled by `ScanWorker` in a `QThread`, so network lookups and analysis do not block the Qt event loop. The worker subscribes to the engine's `scan_started`, `module_started` and `module_completed` events, forwards only the events of its own scan as Qt signals, and unsubscribes when the scan ends. The scan page uses them to show module-by-module progress; the final `ScanResult` is then used to reconcile every row (completed, failed, skipped or cancelled).

Cancellation is requested through the worker's event and is cooperative, as described in section 2. When the engine rejects a request, `ScanResult.error` carries the reason shown to the user.

Signals carry scan completion and failure back to the GUI thread. The worker always emits its `finished` signal so the window can release thread references and restore controls. Closing the window while a scan or screenshot capture is running is deferred until the worker stops.

`ScheduledScanManager` polls for due schedule records with a Qt timer and runs at most one scheduled scan at a time. Manual scans can pause scheduled dispatch. During shutdown, the timer is stopped and the active worker is given an opportunity to finish before the database is closed.

## 8. Persistence and reporting

`DatabaseService` stores scan records, per-module output, normalized findings, scheduled-scan configuration, and screenshot metadata. Each operation uses its own SQLAlchemy session so transaction boundaries remain explicit.

`ReportExportService` converts the structured scan result to CSV or PDF:

- CSV values are neutralized when they could be interpreted as spreadsheet formulas.
- PDF text is escaped before it is passed to ReportLab markup.
- Structured module output is included as data, not interpreted as markup.

## 9. Logging and diagnostics

`app_logging.configure_logging()` is called first in `main.py`. It writes to a rotating file (`logs/domain_intelligence.log` in the application data folder, 1 MB × 5 files) and to the console, and installs an exception hook so crashes inside Qt slots are recorded. Modules use `logging.getLogger(__name__)`. Broad `except Exception` handlers exist only at isolation boundaries (a module, a source, an event listener, the scheduler) and always log the traceback.

## 10. Dependencies, licences and SBOM

Dependencies are declared only in `pyproject.toml` (extras: `screenshots`, `build`, `dev`). The CI generates a CycloneDX SBOM from a clean runtime-only environment and `scripts/license_policy.py` fails the build if a component licence is not compatible with the MIT licence. Release builds attach the SBOM and `THIRD_PARTY_NOTICES.md`, and the PyInstaller spec ships every dependency's licence files. See `docs/SBOM.md`.

## 11. Suggested reading order

For a developer new to the codebase, this sequence follows the primary execution path:

1. `main.py`
2. `core/scanner_engine.py` and `core/domain_names.py`
3. `core/scope_manager.py`
4. `gui/main_window.py`, `gui/scan_worker.py` and `gui/pages/scan_page.py`
5. `modules/subdomain_finder.py` and `modules/threat_intel_analyzer.py`
6. `services/database_service.py`
7. `services/risk_scoring_service.py`
8. `services/screenshot_service.py` and `services/report_export_service.py`
