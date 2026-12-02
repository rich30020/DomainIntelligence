# Sicurezza

## Segnalare una vulnerabilità

Se trovi una vulnerabilità **non aprire una issue pubblica**. Usa la segnalazione privata di
GitHub: scheda **Security** del repository → **Report a vulnerability**.

Indica, se possibile:
- la versione di Domain Intelligence e il sistema operativo;
- i passaggi per riprodurre il problema;
- l'impatto che ritieni possibile.

Riceverai una prima risposta entro 7 giorni. Una volta corretta la vulnerabilità, la
segnalazione verrà resa pubblica insieme alla release che la risolve, citando chi l'ha
segnalata (se lo desidera).

## Versioni supportate

Gli aggiornamenti di sicurezza vengono pubblicati per l'ultima release disponibile.

## Ambito

Rientrano in particolare: aggiramento dei controlli di autorizzazione (moduli attivi,
screenshot), richieste verso host non autorizzati o indirizzi privati (SSRF), iniezione di
formule nei CSV o di markup nei PDF esportati, gestione non sicura dei file locali.

Lo stato delle dipendenze di terze parti si può verificare con l'SBOM pubblicata a ogni
release (vedi [docs/SBOM.md](docs/SBOM.md)).
