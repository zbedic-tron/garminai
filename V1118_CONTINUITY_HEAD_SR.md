# GarminAI Public — KANONSKI DOSIJE v1.1.18 (KOMPLETAN KODNI DELTA PRIPREMLJEN, CLOUD NIJE VERIFIKOVAN)

**Datum:** 29.11.2026. **Poslednja potvrđena cloud/MCP verzija: v1.1.17.** Ovaj dosije prati v1.1.18 spremnu za ručni upload tek nakon lokalnog offline sastavljanja iz ručno preuzetog izvornog repozitorijuma. **Ne tvrditi da su GitHub CI, Render ili novi MCP alat već prošli** dok se to ne proveri.

## v1.1.18 — Release Security Gate

- Novi `garmin_release_gate_v1118.py`: deterministička AST analiza četiri konkretna izvora (`http_server.py`, `garmin_http_staging.py`, `garmin_production_lock_v1117.py`, `mcp_oauth_demo.py`). Strogo očekuje ASGI `GarminPushLockdown` kao prvi middleware, sedam kanonskih `POST /garmin/push/*` ruta sa handlerom `garmin_push_disabled` i odgovorom HTTP 503. Skener blokira drift handlera, metoda, middleware-a i registracije prethodnog MCP alata.
- Novi `garmin_release_gate_http_v1118.py`: **samo read-only** GET `/garmin/ingress/release-gate`; na Renderu čita **samo četiri lokalna izvorna fajla i prikazuje agregatni status bez sadržaja koda**. Ako izvori nisu dostupni ili politika nije ispunjena, vraća `STATIC_GATE_FAILED` i `production_readiness=BLOCKED`.
- Novi **22. autentifikovani MCP** `get_garmin_release_security_gate` čita isti bezbedni snapshot, sa `authenticated_mcp=true` i `subject_scoped=true`. Provera korisničkog OAuth principal-a **nije** dokaz identiteta Garmin webhook pošiljaoca.
- Postojeći 21 MCP alat ostaje bez promene; sedam blokiranih Garmin POST ruta i nezavisni v1.1.17 ASGI middleware ostaju netaknuti. `healthz` i naslovna verzija se posle stvarnog deploymenta menjaju na `1.1.18`.
- U postojećem ASGI `lifespan` startup-u `require_release_gate_pass()` mora proći pre pokretanja aplikacije. Ako je repo source drift ili bilo koji fiksni fajl nedostupan, startup baca `GARMIN_RELEASE_SECURITY_GATE_BLOCKED`. Time nezavisan Render autoDeploy ne može tiho otvoriti aplikaciju sa oslabljenom kanonskom blokadom (uz moguć rizik nedostupnosti servisa pri neuspehu; bez migracija i upisa).
- Existing GitHub Actions regresija proširena je na **`push` na `main`** (uz postojeći `pull_request`), tako da tvoj ručni web commit automatski pokreće pune Python, Node/Edge i OAuth/browser testove, a ne samo PR.
- Novi unit i integracioni testovi proveravaju pozitivni statički gate, fail-closed regresije i da public GET / privatni MCP ne odobravaju live Garmin prijem.

## Trenutno verifikovano

- Originalni add-only skener ima lokalno 26 PASS i 1 očekivani SKIP u izolovanom okruženju, bez punog repozitorijuma. Offline builder je dodatno testiran na sintetičkoj lokalnoj kopiji strukture; to nije zamena za stvarni GitHub CI.
- **Puni regresioni testovi nad aktuelnim repozitorijumom još nisu pokrenuti u ovom razgovoru**, jer nije dostavljen aktuelni repo ZIP. Ne koristiti `STATIC_GATE_PASS` da bi se zaključio neki od šest Garmin produkcionih dokaza.

## Koraci do v1.1.18 potvrde

1. Korisnik ručno preuzima GitHub repozitorijum kao ZIP (bez ChatGPT/GitHub konektora), ili prosleđuje taj ZIP u ChatGPT radi offline sastavljanja.
2. Offline builder proverava ulazni kod i iz njega pravi `GarminAI-Public-v1.1.18-GitHub-Upload-Ready-Delta.zip`, ispod 100 fajlova, bez mrežnog pristupa ili promene originala.
3. Korisnik ručno uploaduje **samo sadržaj generisanog upload-ready ZIP-a**, zadržavajući putanje; commit pokreće GitHub Actions full CI. Ako postoji greška, ne potvrđivati novu cloud verziju.
4. Render `/healthz` treba da vrati `1.1.18`, javni GET `/garmin/ingress/release-gate` `STATIC_GATE_PASS`, uz `production_readiness=BLOCKED`.
5. GarminAI MCP `Refresh tools` očekuje 22 alata; pozvati samo `get_garmin_release_security_gate` read-only. Bez upisa i realnih Garmin aktivnosti.

**Nepregovarivo:** 0 EUR dodatnih troškova, ZIP <100 fajlova, nema live Garmin push-a, AI deljenja, automatskog retry-ja, stvarnih aktivnosti, Neon/D1 migracija, Cloudflare deploymenta, novih env varijabli ili tajni. Garmin zvanični sender-auth, edge provenance, live ACK deadline i ugovorna AI pravila ostaju posebne produkcione blokade (`0/6`, `BLOCKED`).
