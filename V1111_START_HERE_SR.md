# GarminAI Public v1.1.11 — START HERE (SR)

**Stanje paketa: pripremljen i lokalno testiran; NIJE instaliran na Cloudflare/Render, niti je MCP live testiran.**
**Prethodna stvarno potvrđena verzija:** v1.1.10 `VERIFIED_ACKED` (D1 `ACKED_SYNTHETIC`, Neon `MATCHED`, `neon_independently_queried=true`, 3 preuzimanja, `attention=NONE`).

## Namena

Nova **izolovana sintetička laboratorija** za nadzor jedne pseudonimizovane testne isporuke po autentifikovanom korisniku:
- D1 transakciono ograničenje od **četiri** prihvaćena `claim` zahteva po v1.1.11 događaju.
- Ograničen dnevnik `SEED`, `CLAIM`, `FAIL`, `ACK` — samo unapred dozvoljeni kodovi, ukupno najviše **10** redova po događaju, privatni MCP prikazuje poslednjih **6**.
- `age_bucket` (`UNDER_30M`, `30M_TO_24H`, `OVER_24H`) izveden iz **vremena kreiranja fiktivnog D1 zapisa**, nije izmerena dostavna latencija ili garancija SLA.
- `get_synthetic_delivery_monitor` je **read-only** za verifikovanog korisnika; `run_synthetic_delivery_monitor_scenario` je isključen dok ga operater posebno ne aktivira.
- Nema realnog Garmin prijema, automatskog retry-ja, scheduler-a, javne korisničke istorije ili šetnje kroz druge naloge.

## Koraci u pravilnom redosledu

**1. Sačuvaj/raspakuj ZIP kao delta preko postojećeg koda.** Za GitHub upload poštuj putanje `public/`, bez prepisivanja nevezanih fajlova. Korisnikov postojeći folder za Cloudflare je:

```powershell
$folder = 'D:\Downloads\GarminAI-Public-v1.1.6'
$zip = 'D:\Downloads\GarminAI-Public-v1.1.11-Synthetic-Delivery-Monitor-Delta.zip'
Expand-Archive -LiteralPath $zip -DestinationPath $folder -Force
Set-Location "$folder\public\edge_lab_v116"
Test-Path '.\wrangler.toml'
```

**STOP** ako poslednja komanda nije `True`. Nikada ne rekreiraj staru D1 bazu, ne pokreći originalni Setup skript i ne menjaj tajne.

**2. Cloudflare Workers Free + postojeći D1** (jedna aditivna migracija i Worker deploy; nema novog resursa):

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File '.\Install-Monitor-V1111.ps1' -Deploy
```

Potvrde u skripti: `FREE`, zatim `SYNTHETIC`. Očekivano:

`PASS: Existing synthetic Cloudflare Worker upgraded with v1.1.11 monitor.`

Ako skripta prijavi STOP, pošalji tekst greške bez tokena. Može se ponovo pokrenuti nakon analize, jer ne rotira tokene; **ne** pokretati `Setup-Cloudflare-Free.ps1`.

**3. GitHub + Render Free:** Prebaci samo izmenjene `public/` fajlove, commit. `/healthz` treba da vrati `version:"1.1.11"`, a `GET /garmin/ingress/delivery-monitor` `version:"1.1.11"`, `production_readiness:"BLOCKED"`, `operator_synthetic_test_enabled:false`.

**4. ChatGPT privatni GarminAI MCP → Refresh tools.** Očekivano ukupno **15** alata. Pozvati samo read-only `get_synthetic_delivery_monitor`. Pošto je ovo **nov** izolovan v1.1.11 fiktivni događaj, očekivano početno stanje je `NOT_STARTED`. Stari v1.1.8 `ACKED_SYNTHETIC` **ostaje nepromenjen**; stari v1.1.10 `VERIFIED_ACKED` je druga provera i ne treba ga ponavljati.

**5. Tek zasebno dogovoren live sintetički test:** Render Environment `GARMINAI_EDGE_MONITOR_STAGING_ENABLED=1`; svi raniji operator flags ostaju `0`. Pozvati `run_synthetic_delivery_monitor_scenario` sa tačnim `confirmation="RUN_SYNTHETIC_MONITOR_V1111"` i scenario redom:

`SEED_PENDING` → `SIMULATE_NEON_UNAVAILABLE` → `SIMULATE_ACK_UNAVAILABLE` → `RECOVER`.

U ovoj fazi **jedino** treći i četvrti scenario smeju da upišu fikcionu Neon inbox aktivnost, idempotentno. `SIMULATE_NEON_UNAVAILABLE` ne prekida realni Neon. Posle svakog koraka pozvati read-only monitor i uporediti stanje. Očekivani završni rezultat, samo ako stvarni test prođe: `PASS`, `ACKED_SYNTHETIC`, `attempts:3`, `remaining_attempts:1`, `attention:NONE`. Zatim vratiti `GARMINAI_EDGE_MONITOR_STAGING_ENABLED=0`. Ostatak env konfiguracije ostaje netaknut.

## Šta ne radimo

- Ne uključujemo Garmin Endpoint Configuration ni javni push webhook. Produkcioni Garmin prijem ostaje 503.
- Ne čitamo stvarne Garmin aktivnosti, ne šaljemo Garmin podatke u AI i ne tvrdimo da imamo dozvolu za live AI obradu.
- Ne menjamo Neon migracije 001–005, postojeći Cloudflare D1, `LAB_TOKEN`, `BRIDGE_TOKEN`, OAuth ili RLS/roles.
- Ne uvodimo automatski scheduler, ne tvrdimo da je istorija pravih grešaka dostupna. Ovaj dnevnik sadrži **samo simulirane kodove**.
- **0 € dodatnih troškova:** ostajemo na postojećim besplatnim planovima. Zaustaviti se ako servis zatraži plaćanje.

## Lokalna verifikacija

- Python `pytest`: **296 PASS + 104 podtesta PASS**.
- Node/Edge: **59 PASS**; v1.1.11 test `node:sqlite` koristi Node >=22 (korisnik ima Node 26), dok postojeći worker ostaje kompatibilan s Cloudflare Workers runtime-om.
- OAuth browser simulacije: **63 PASS** (31 + 8 + 17 + 7).
- Python i JS sintaksa + lokalna SQLite migracija provereni; PowerShell proverena statički, **nije pokrenuta na Windowsu**. `mcp` paket lokalno nije instaliran; Render deployment i Cloudflare daljinski nisu testirani.

## Bezbedan rollback

Ako Render deploy ne uspe, vrati prethodni GitHub commit (v1.1.10) i ostavi Cloudflare D1 aditivne tabele netaknutim. Ako Cloudflare deploy ne uspe, ne uklanjaj baze ni tajne; stara trasa može ostati na prethodnoj verziji. U svakom slučaju operator flag ostaje `0`.
