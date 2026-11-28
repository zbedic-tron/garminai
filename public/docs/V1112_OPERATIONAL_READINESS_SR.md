# GarminAI Public v1.1.12 — Synthetic Delivery Operational Readiness

**Datum:** 28.11.2026. **Status:** lokalno pripremljeno i testirano; stvarni v1.1.12 deployment i MCP provera nisu izvedeni u trenutku pakovanja.

## Cilj

Jedna kontrolna lista za **sintetičku** laboratoriju, bez novih testnih upisa. Spaja bezbednu konfiguracionu proveru sa dve postojeće, **različite** privatne verifikacije:

1. **v1.1.8 recovery fixture:** `get_synthetic_delivery_integrity` koristi D1 plus **stvarni nezavisni, RLS-ograničeni Neon SELECT** (v1.1.10), i zahteva podudaranje jednog fiktivnog zapisa.
2. **v1.1.11 monitor fixture:** `get_synthetic_delivery_monitor` proverava da je **poseban** fiktivni D1 događaj završio `ACKED_SYNTHETIC`, bez preostale potrebe za intervencijom. **Neon ovog v1.1.11 događaja nije nezavisno upitan ovim auditom.**
3. **Operator flags:** proverava da je pet mutirajućih testnih prekidača ugašeno (tačno `0` ili nepostojeće) i da nema zahteva za legacy live flag. Neočekivane vrednosti poput `false` ne dobijaju automatski pozitivan rezultat.

Privatni MCP `get_synthetic_operational_readiness` radi samo sa verifikovanim korisnikom, nikada sa parametrima proizvoljnog korisničkog ID-a. Ne vraća tokene, identifikatore, stored payload ili istoriju reda. Poziva isključivo postojeće **read-only** module; ne poziva `seed`, `claim`, `ack`, `fail`, retry, Garmin API ili webhook.

Javna konfiguraciona ruta `GET /garmin/ingress/operational-readiness` nema pristup korisničkoj D1/Neon evidenciji i ne zaključuje da je live dostava dozvoljena.

## Operativna semantika

- `operational_state=SYNTHETIC_BASELINE_VERIFIED`: pet testnih prekidača ugašeno, legacy live request ugašen, v1.1.8 Neon/D1 fixture `VERIFIED_ACKED` **i** v1.1.11 D1 fixture `ACKED_SYNTHETIC`. Ovaj status znači **samo da su ti konkretni sintetički uzorci provereni**. Nije SLA, globalno stanje svih korisnika ili dozvola za stvarne podatke.
- `operational_state=REVIEW_REQUIRED`: aktivan/nekonvencionalan operator flag, neslaganje, ranije nepotvrđen test, ostao PENDING ili indikator zaostajanja/limita.
- `operational_state=INDETERMINATE`: D1/Neon audit nije mogao dati pouzdan odgovor, ili je format rezultata nepouzdan. Greške ne prikazuju token/exception string.
- `production_readiness=BLOCKED`, `private_live_beta_authorized=false` **uvek**, uključujući na zelenom sintetičkom rezultatu.

Stari kontrolni signali `TRUSTED_GARMIN_SENDER_PROVENANCE_UNVERIFIED`, `RENDER_FREE_COLD_START_DEADLINE_NOT_GUARANTEED`, `PUBLIC_WEBHOOK_DURABLE_ACK_PATH_NOT_VALIDATED`, `GARMIN_TERMS_AI_AND_THIRD_PARTY_SHARING_REVIEW_PENDING` i dalje važe. Nema autentifikacije stvarnog Garmin pošiljaoca, automatskog background retry-a, produkcione garancije Garmin roka, ni pravnog odobrenja za AI deljenje.

### Konfiguracija koja treba da ostane isključena

```text
GARMINAI_PUSH_REHEARSAL_STAGING_ENABLED=0
GARMINAI_EDGE_BRIDGE_STAGING_ENABLED=0
GARMINAI_EDGE_RECOVERY_STAGING_ENABLED=0
GARMINAI_EDGE_RELIABILITY_STAGING_ENABLED=0
GARMINAI_EDGE_MONITOR_STAGING_ENABLED=0
GARMINAI_GARMIN_PUSH_ENABLED=0 (ili ne postoji)
```

Ne menjati postojeće OAuth/ChatGPT staging zastavice potrebne da se korisnik autentifikuje; nisu mutirajući sintetički test flagovi.

## Instalacija (nema Cloudflare koraka)

1. Raspakovati diferencijalni `GarminAI-Public-v1.1.12-Synthetic-Operational-Readiness-Delta.zip` tako da se izmene preslikaju u isti `public/` GitHub projekat. Ne menjati `wrangler.toml`, Cloudflare Worker, D1, Neon SQL, postojeće tokene ili Render Environment.
2. Napraviti GitHub commit, sačekati automatski Render Free deploy. Proveriti `GET https://garminai-public-demo.onrender.com/healthz` (`version=1.1.12`).
3. Proveriti `GET https://garminai-public-demo.onrender.com/garmin/ingress/operational-readiness` (`version=1.1.12`, `production_readiness=BLOCKED`, `operator_synthetic_test_flags_disabled=true`). Ovo je samo **konfiguracioni** status, nije nezavisna D1/Neon provera.
4. U ChatGPT GarminAI MCP uraditi **Refresh tools** (očekuje se 16 alata). Pozvati **isključivo** `get_synthetic_operational_readiness` bez parametara.
5. Očekivanje, ako se nijedan stari sintetički zapis niti flag nije promenio: `status=OK`, `operational_state=SYNTHETIC_BASELINE_VERIFIED`, `previous_recovery_fixture_integrity=VERIFIED_ACKED`, `previous_recovery_neon_independently_queried=true`, `monitor_fixture_d1_delivery=ACKED_SYNTHETIC`, `monitor_neon_independently_queried=false`, `production_readiness=BLOCKED`. **Očekivanje nije unapred potvrđen rezultat.**
6. Ako se pojavi `REVIEW_REQUIRED` ili `INDETERMINATE`, ne pokretati replay niti menjati bazu. Proveriti samo javnu konfiguraciju, pa dijagnostikovati privatni rezultat. Ne deliti tajne i korisničke identifikatore u razgovoru.

## Testiranje i granice dokaza

- Python regresija: **309 testa + 123 podtesta PASS**.
- Cloudflare/Edge Node regresija: **59 PASS**.
- OAuth/browser JS simulacije: **63 PASS** (7 + 8 + 31 + 17).
- Aplikacija nije lokalno kompletno startovana zbog odsustva Python paketa `mcp`; zato je stvarni `GET /healthz` / privatni MCP test nakon Render deploya obavezan.
- Nije pokrenut novi pravi Cloudflare/Neon poziv iz v1.1.12; lokalni testovi koriste potpisane test-principale i injektovane read-only odgovore.

## Trajna ograničenja

**0 EUR dodatnih troškova.** Bez novih resursa, plaćenih planova, live Garmin aktivnosti, Garmin Push Endpoint Configuration, user-data AI share, novih SQL migracija, podizanja autoriteta RLS uloge ili rotacije `LAB_TOKEN` / `BRIDGE_TOKEN`.
