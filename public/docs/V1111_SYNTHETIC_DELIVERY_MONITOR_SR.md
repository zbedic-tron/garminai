# v1.1.11 Synthetic Delivery Monitor — tehnički opis

## Pouzdanost i granice

- Odvojeni `lab_monitor_v1111` i `lab_monitor_history_v1111` u **postojećem** Cloudflare D1 (bez podataka o stvarnim trkama ili aktivnostima). **Ne diraju** `lab_recovery_v118` i postojeći potvrđen v1.1.10 audit.
- `recipient_key` i `event_id` su HMAC pseudonimi fiksnog fiktivnog događaja izvedeni na Renderu po verifikovanom OAuth `subject`; D1 nikad ne dobija pravi subject, Garmin userId, podatke o aktivnosti ili tokene. Samo serverov `BRIDGE_TOKEN` omogućava odabrani upis.
- D1 `UPDATE ... WHERE attempt_count<4 AND acked_at IS NULL` uslov je na nivou baze, ne samo proveravan u Python-u; u `D1.batch` atomarno je povezan sa unosom `CLAIM` koda. Worker vraća i `claim_accepted` na osnovu rezultata baš tog UPDATE-a. Ovo nije distribuirani scheduler, lease ili opšti retry mehanizam.
- Dnevnik koristi allowlist kodove `NONE`, `SIMULATED_NEON_UNAVAILABLE`, `SIMULATED_D1_ACK_UNAVAILABLE`, bez stvarnih exception poruka. Redovi su jedinstveni za kombinaciju korisnik/događaj/pokušaj/akcija. Događaj može imati najviše 1 SEED + 4 CLAIM + 4 FAIL + 1 ACK = **10** redova, a MCP vraća samo poslednjih 6. Ne postoji opšte listanje redova niti sirovih datuma preko javnog API-ja.
- `age_bucket` je starost od CREATE datuma fiktivnog događaja prema Cloudflare D1 satu. To **nije izmereno vreme dostave**. Ako je zapis PENDING najmanje 30 minuta, MCP signalizira `PENDING_AGED_REVIEW`. Kada se pređe limit, `ATTEMPT_LIMIT_REACHED` zahteva analizu operatera; nema automatskog pokušaja broj 5.
- Prijemni Worker nikada ne inicira pozive ka Renderu ili Neonu. Samo autentifikovani MCP poziv sa zasebnim operator flagom može pokrenuti D1 `seed/claim/fail/ack`.
- Render se prema postojećem `_bridge_config` obraća isključivo poznatom `https://garminai-synthetic-edge-v116.zbedic.workers.dev`, bez HTTP-a, proxy-ja ili redirecta. Endpointi `/_lab/monitor/*` odbijaju pokušaje bez valjanog bridge tokena, ispravnog HMAC `event_id` ili van striktne sintetičke JSON šeme.
- ACK se upisuje tek posle potvrđenog Neona putem postojećeg `_synthetic_neon_write` i dvostruke idempotentne kontrole. D1 ACK u izolaciji nije nezavisni Neon audit; raniji `get_synthetic_delivery_integrity` odnosi se na drugi, v1.1.8 događaj.

## Privatni MCP alati

1. `get_synthetic_delivery_monitor(ctx)`: samo `inspect`, bez zahteva za uključivanjem testnog flag-a. Vraća grubo stanje, poslednjih 6 action/kod oznaka, bucket starosti, budžet i attention; nikada source ID, tokene, SQL, raw exception, Garmin sadržaj.
2. `run_synthetic_delivery_monitor_scenario(confirmation,scenario,ctx)`: zahteva `RUN_SYNTHETIC_MONITOR_V1111` i `GARMINAI_EDGE_MONITOR_STAGING_ENABLED=1`. Dozvoljeni samo `SEED_PENDING`, `SIMULATE_NEON_UNAVAILABLE`, `SIMULATE_ACK_UNAVAILABLE`, `RECOVER`. Nakon testiranja isključiti flag.

## Pravila implementacije koja moraju ostati

- `GARMINAI_PUSH_REHEARSAL_STAGING_ENABLED=0`, `GARMINAI_EDGE_BRIDGE_STAGING_ENABLED=0`, `GARMINAI_EDGE_RECOVERY_STAGING_ENABLED=0`, `GARMINAI_EDGE_RELIABILITY_STAGING_ENABLED=0` po završenim starim testovima.
- RLS Neon `garminai_app` ostaje FORCE, bez dodatnih dozvola ili migracija.
- JavaScript testovi kroz lokalni SQLite stvarno izvršavaju novu D1 SQL šemu; zahtevaju Node >=22. API Cloudflare D1 i konkretni tok će se ipak dokazati tek korisnikovom instalacijom i MCP testom.
- Nijedna live Garmin pošiljka nije obrađena. AI/licencna dozvola, autentifikacija stvarnog pošiljaoca i 30s deadline blokiraju produkciju.
