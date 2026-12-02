$ErrorActionPreference = "Stop"

Write-Host "=== Domain Intelligence - build Windows EXE ===" -ForegroundColor Cyan

if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    throw "Ambiente virtuale non trovato. Crealo con: python -m venv .venv"
}

$Python = ".\.venv\Scripts\python.exe"

# Dipendenze dell'applicazione, screenshot (Playwright) e PyInstaller,
# tutte dichiarate in pyproject.toml.
& $Python -m pip install --upgrade pip
& $Python -m pip install -e ".[screenshots,build]"

# Controllo rapido prima della build: i test devono passare.
& $Python -m pip install -e ".[dev]"
& $Python -m pytest -q
if ($LASTEXITCODE -ne 0) { throw "Test non superati: build interrotta." }

& $Python -m PyInstaller --clean --noconfirm .\DomainIntelligence.spec

Write-Host "Build completata. Avvio di prova:" -ForegroundColor Green
Write-Host ".\dist\DomainIntelligence\DomainIntelligence.exe"
Write-Host "Nota: per gli screenshot installa Chromium con: $Python -m playwright install chromium"
