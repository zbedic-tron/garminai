# GarminAI Public — KANONSKI DOSIJE v1.1.21 (LOKALNA DELTA PRIPREMLJENA)

# GarminAI Public — milestone kontinuitet v1.1.21 (PRIPREMLJEN; CLOUD NEPOTVRĐEN)

**Datum:** 29.11.2026. **Poslednja direktno potvrđena HTTP + MCP verzija: v1.1.20**.
CI za v1.1.20 nije dostavljen; ne izmišljati PASS. Ovaj dokument čuva prelazni
status dok korisnik ručno ne uploaduje v1.1.21.

## Nepromenljiva pravila projekta

- Korisnik je uklonio GitHub plugin i izričito zabranio automatski pristup
  GitHub repozitorijumu. **Ne otvarati, pretraživati niti menjati GitHub** dok
  korisnik izričito ne izda novo odobrenje za tu konkretnu radnju.
- Ja pripremam isključivo **diferencijalne ZIP-ove <100 fajlova**, korisnik
  raspakuje, ručno uploaduje i commituje; zatim Render/healthz/dijagnostika,
  Refresh tools, direktan read-only MCP.
- **0 € dodatnih troškova**, bez plaćenih servisa, migracija Neon/D1, izmena
  Cloudflare/Render env, Cloudflare Worker, aktivacije live Garmin push-a,
  automatizovanog retry-ja, Garmin Endpoint Configuration, stvarnih Garmin
  aktivnosti, deljenja podataka sa AI, pribavljanja tajni ili partner dokumenata.
- Produkcioni prijem **BLOCKED**, svih **6 dokaznih kapija PENDING (0/6)**.
  Nikada ne predstavljati lokalni synthetic/self-test kao validaciju stvarnog
  Garmin identiteta. Sledeći spoljašnji uslov je zvanična sender specifikacija.

## Potvrđeni v1.1.20 milestone

Korisnikov `/healthz` v1.1.20; `/garmin/ingress/cross-layer-audit` status
`CROSS_LAYER_CONSISTENT` (3/3), 0/6, BLOCKED; nakon Refresh tools asistent je
pronašao 24 MCP alata i direktno pozvao
`get_garmin_cross_layer_safety_audit`: `authenticated_mcp=true`,
`subject_scoped=true`, 3/3, BLOCKED. Izveštaj sa dokazima:
`V1120_VERIFIED_MILESTONE_MANIFEST.json` i `V1120_VERIFIED_MILESTONE_CONTINUITY_SR.md`.

## Nova lokalna v1.1.21

`Offline Negative Canary Matrix`: 36 negativnih fiksnih in-memory proba,
postojeći Cross-Layer audit mora svih 36 odbiti; bazna provera mora biti
`CROSS_LAYER_CONSISTENT`; u suprotnom `CANARY_MATRIX_REVIEW_REQUIRED`.
Dodata GET `/garmin/ingress/negative-canaries` i **25. authenticated MCP**
`get_garmin_negative_canary_matrix`. Ni jedan alat/endpoint ne grantuje
produkciju. Pojedinačne verzije starih kontrola ostaju 1.1.17, 1.1.18,
1.1.19 i 1.1.20; `/healthz` cele aplikacije očekuje 1.1.21.

**Lokalno:** 471 Python PASS, od toga 434 podtesta; 48 Node/Edge PASS;
63 browser/OAuth PASS. **7 neizvršenih** MCP zavisnih integracionih testova
čekaju GitHub CI, jer lokalno `mcp` Python paket nije dostupan. Testovi namerno
pokvarenih sintetičkih izveštaja su prošli (36/36).

## Nastavak

Na GitHub uploadovati sadržaj `GarminAI-Public-v1.1.21-GitHub-Upload-Ready-Delta.zip`,
zatim proveriti GitHub Actions, Render `/healthz` 1.1.21, novu GET rutu
`CANARY_MATRIX_PASS` sa 36/36 i 0/6, **Refresh tools** i direktni read-only MCP
`get_garmin_negative_canary_matrix`. Tek tada označiti HTTP/MCP potvrdu.
Sledeći release milestone ponovo mora imati zaseban JSON manifest + kontinuitet.

---

## Istorijski statusi (važe u trenutku pisanja)

# GarminAI Public — KANONSKI DOSIJE v1.1.20 (LOKALNI DELTA PRIPREMLJEN)

**Datum: 29.11.2026.** Poslednja korisnički potvrđena cloud HTTP verzija je **v1.1.19** (`/healthz` i Evidence Readiness), dok direktni 23. MCP i GitHub Actions za v1.1.19 nisu potvrđeni u ovom razgovoru. **v1.1.20 je tek lokalno pripremljena** i čeka korisnikov ručni upload i cloud/MCP potvrdu.

## v1.1.20 — Cross-Layer Safety Audit

- Tri nezavisna postojeća read-only izveštaja: v1.1.17 ASGI route snapshot, v1.1.18 lokalni AST Release Gate, v1.1.19 offline Evidence Readiness 6/6 PENDING. Nova čista funkcija proverava njihovu doslednost, stroge tipove i redosled kapija; izveštava samo fiksne error code vrednosti.
- Novi GET `/garmin/ingress/cross-layer-audit` bez prihvata query/body/header ulaza, i novi **24. authenticated MCP** `get_garmin_cross_layer_safety_audit`. Ne čita Garmin podatke, Neon, D1, Cloudflare; ne upisuje ništa.
- Očekivano `CROSS_LAYER_CONSISTENT` uz tri uspešne interne provere; kod drifta `CROSS_LAYER_DRIFT_REVIEW_REQUIRED`. U oba slučaja `production_readiness=BLOCKED`, `evidence_gates_verified=0`, `live_garmin_push_enabled=false`. **Ovo nije dokaz stvarnog Garmin sender auth-a.**
- Lokalna regresija: 459 Python PASS, 421 subtest PASS (unutar Python), 48 Edge PASS i 63 OAuth/browser PASS. Sedam Python testova nije izvršeno zbog nedostajućeg `mcp` paketa u lokalnom okruženju; puni GitHub CI nije potvrđen.
- Od korisnika: bez automatskog pristupa GitHub-u, isključivo ručni upload sadržaja diferencijalnog ZIP-a sa istim putanjama, zatim Render `/healthz` v1.1.20, nova dijagnostika, Refresh tools i read-only MCP poziv. 0 EUR dodatnih troškova.

**Naredna prepreka:** `OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED`. Bez live Garmin push-a, novih migracija, env promena, stvarnih aktivnosti, AI sharing ili auto retry. Priloženi kontinuitet `V1120_CONTINUITY_SR.md` i `V1120_MANIFEST.json` omogućavaju prelazak u drugi thread.

---

## Istorijski dosije do v1.1.19 (stare statusne oznake važe samo za vreme njihovog pisanja)

# GarminAI Public — KANONSKI DOSIJE v1.1.19 (OFFLINE DELTA PRIPREMLJEN; CLOUD ČEKA RUČNI UPLOAD)

**Datum:** 29.11.2026. **Poslednja potvrđena cloud/MCP verzija: v1.1.18**, po korisnikovom prikazanom Render `/healthz` i `release-gate` odgovoru, i njegovom izveštaju da je 22. MCP alat uspešno pozvan u drugom razgovoru. `STATIC_GATE_PASS`, `0/6`, `production_readiness=BLOCKED`. Novi v1.1.19 nije još deployovan niti direktno MCP potvrđen.

## v1.1.19 — Official Sender Evidence Readiness (schema-only offline preflight)

- Novi `garmin_sender_evidence_readiness_v1119.py` proverava neizmenjivost svih šest kanonskih naziva kapija i očekivanih vrsta dokaza iz v1.1.13/v1.1.14. **Odbija** duplikate, promenu redosleda, novu ili promenjenu vrstu dokaza, samoproglašeno `VERIFIED/APPROVED`, dokument, reference i dodatna polja. Testne vrednosti se nikada ne ispisuju.
- `POLICY_PREFLIGHT_PASS` znači isključivo *ispravan prazan checklist*, ne zvaničnu verifikaciju. Sve kapije **PENDING, 0/6**; produkcija `BLOCKED`. Novi `review_track` nazivi su interni raspored revizije, ne Garmin partner-spec.
- Novi read-only GET `/garmin/ingress/evidence-readiness`, bez prijema podataka i bez ulaza preko headera/query parametara; i novi **23. MCP** `get_garmin_sender_evidence_readiness`, samo verifikovan subjekt. Postojeći 22 alata, ASGI `GarminPushLockdown`, v1.1.18 startup gate i sedam POST/503 odbijenih ruta ostaju nepromenjeni.
- `/healthz` posle stvarnog deploya `1.1.19`; postojeći `/garmin/ingress/release-gate` ostaje statički audit modul verzije `1.1.18`, što nije kontradikcija.
- Lokalno: **449 Python PASS, 377 Python podtestova PASS, 48 Node/Edge PASS, 63 OAuth/browser PASS**; 25 negativnih sintetičkih kandidata je u sklopu Python PASS. **7 MCP-zavisnih Python integracionih provera čeka GitHub CI**, jer u lokalnom okruženju nema instaliranog paketa `mcp`. Ne računati ih kao PASS.
- Korisnik *isključivo ručno* uploaduje diff sadržaj i radi commit. Asistent **ne pristupa GitHub nalogu**, ni uz postojeće dozvole. Ostaju 0 €, bez real Garmin push-a, AI sharing-a, auto retry-ja, env/Render/Neon/D1/Cloudflare promena, tajni i stvarnih Garmin podataka.

Više detalja: `public/docs/V1119_EVIDENCE_READINESS_SR.md` i `V1119_START_HERE_SR.md`. Sledeća blokada: `OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED`.

---

## Istorijski dosije do v1.1.18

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


---

## Istorijski dosije do v1.1.17

# GarminAI Public — KANONSKI PROJEKTNI DOSIJE v1.1.17 (KOD NA PREGLEDNOJ GRANI)

**Datum:** 28.11.2026. **Poslednja stvarno potvrđena cloud/MCP verzija: v1.1.16**, isključivo u read-only sintetičkom opsegu. **v1.1.17 još NIJE cloud/MCP potvrđen.** Produkcioni Garmin prijem ostaje `BLOCKED`.

## v1.1.17 — Production Push Lockdown Guard (safety-in-depth)

- Novi `public/garminai_public/garmin_production_lock_v1117.py`: nezavisni **ASGI middleware** blokira POST, PUT, PATCH i DELETE na kanonskom `/garmin/push` i `/garmin/push/*` pre izvršavanja čak i budućih pogrešno dodatih handlera. Ne čita body, proxy zaglavlja, IP, tokene ili env.
- Postojećih sedam `/garmin/push/*` POST ruta i dalje eksplicitno poziva `garmin_push_disabled` i vraća HTTP 503. Middleware je druga, nezavisna linija zaštite; CI testovi simuliraju pogrešno dodat handler i proveravaju da se ne izvrši.
- Nova GET `/garmin/ingress/production-lock` i 21. MCP `get_garmin_production_lockdown` proveravaju **samo metadata tekućeg ASGI procesa**: da je middleware instaliran, svih sedam ruta istih, bez neočekivanih push ruta, bez promenjenih metoda ili handlera.
- Očekivani read-only status `LOCKED_ROUTE_SNAPSHOT` nije dokaz o stvarnoj mrežnoj topologiji, reverse proxy konfiguraciji ili Garmin autentifikaciji. Kod promene ruta ili uklanjanja middleware-a prijavljuje `ROUTE_DRIFT_REVIEW_REQUIRED`; `production_readiness=BLOCKED` je bezuslovan.
- Nije uveden autentični Garmin sender verifier, live webhook, database write, Cloudflare deployment, novi secret, env flag, automatski retry, real activity ingest ili AI deljenje. **Nijedna od šest Garmin sender evidence kapija nije potvrđena (0/6).**

## Uslovi za završetak

1. Pun offline CI Python, Node Edge i OAuth/browser PASS na preglednoj grani.
2. Kontrolisani merge u `main`; Render `/healthz` v1.1.17, GET `/garmin/ingress/production-lock` `LOCKED_ROUTE_SNAPSHOT`, `asgi_lockdown_middleware_installed=true`, `existing_push_routes_unchanged=true`, `production_readiness=BLOCKED`.
3. ChatGPT GarminAI MCP Refresh tools: očekuje se **21** alat; novi `get_garmin_production_lockdown` read-only i subjektno ograničen; ne raditi upise niti stvarni Garmin push.
4. Garmin partnerska sender-auth specifikacija i pravo deljenja Garmin podataka sa AI/trećim stranama ostaju van domašaja ovog testa. Ne uključivati Garmin Endpoint Configuration.

**Pravila:** 0 EUR dodatnih troškova; GitHub diff <100 fajlova; bez promene Neona, Cloudflare-a, Garmin konfiguracije i Render env bez izričitog odobrenja.

---

## Istorijski dosije do v1.1.16 (starije statusne oznake su istorija)

# GarminAI Public — KANONSKI PROJEKTNI DOSIJE v1.1.16 (CLOUD + MCP READ-ONLY POTVRĐENO)

**28.11.2026.** Poslednja potvrđena cloud/MCP verzija: **v1.1.16** (samo sintetički/read-only opseg). Produkcioni Garmin prijem ostaje `BLOCKED`. Sve istorijske oznake „nije deployovano“ u prethodnim poglavljima predstavljaju tadašnje stanje i više nisu aktuelne.

## Potvrđeni rezultati

- PR #3 uspešno spojen u `main`, commit `aba56a75120f586918d5a5a5930a6530e756ad29`; read-only GET `/garmin/ingress/threat-model` i 20. MCP `get_synthetic_ingress_threat_model`.
- GitHub Actions run `46143485250` uspešan: **387 Python PASS, 300 Python podtestova PASS, 48 Edge/Node PASS, 63 OAuth/browser PASS**, ukupno 798.
- Korisnik je potvrdio da Render `/healthz` prikazuje `1.1.16`, `/garmin/ingress/threat-model` daje očekivani odgovor i da je urađen MCP `Refresh tools`. Render JSON ovde nije direktno ponovo očitan; potvrda je korisnikova.
- **U ovoj sesiji direktno pozvan 20. MCP alat:** `get_synthetic_ingress_threat_model` vratio `version=1.1.16`, `mode=OFFLINE_TRUSTED_INGRESS_THREAT_MODEL`, `status=LAB_PASS`, `synthetic_scenarios=24`, `synthetic_scenarios_passed=24`, `authenticated_mcp=true`, `subject_scoped=true`, `read_only=true`.
- Svaka od 24 izmišljene negativne probe vratila `result=PASS`, `sender_authenticated=false` i `production_ingress_authorized=false`. To potvrđuje ispravno laboratorijsko odbijanje, **ne** stvarnu Garmin autentifikaciju.
- `production_readiness=BLOCKED`, `live_garmin_push_enabled=false`, `ai_data_sharing_enabled=false`, `automatic_retry_enabled=false`, `cloudflare_worker_scope=SYNTHETIC_ONLY`, `neon_independently_queried=false`, šest Garmin sender evidence kapija `0/6`.
- Nije pozivan stvarni Garmin, nije otvaran live push, nisu učitavane stvarne aktivnosti niti izvršavani Neon/D1 upisi ili Cloudflare migracije.

## Dalji korak

Prioritet i dalje `OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED`: pribaviti i proveriti zvaničnu partnersku specifikaciju autentifikacije webhook pošiljaoca, pa zasebno dokumentovati stvarni trusted-edge trust boundary, trajni live ACK/deadline i Garmin ugovorna pravila za AI i treće strane. Sintetički PASS ne zatvara nijednu od šest evidencionih kapija.

**Nepregovariva pravila:** 0 EUR dodatnih troškova, diferencijalni ZIP <100 fajlova, bez live Garmin prijema, stvarnih aktivnosti, automatskog retry-ja, AI deljenja ili promena infrastrukture bez posebnog odobrenja.

---

## Istorijski dosije do v1.1.16 (čuvati kao hronologiju)

# GarminAI Public — KANONSKI PROJEKTNI DOSIJE v1.1.16 (KOD NA PREGLEDNOJ GRANI)

**28.11.2026.** Poslednja stvarno potvrđena cloud/MCP verzija: **v1.1.15** (read-only, 14/14 sintetičkih ACK testova). **v1.1.16 još nije deployovan niti potvrđen stvarnim MCP pozivom.** Produkcioni Garmin push ostaje `BLOCKED`.

## v1.1.16 — Offline Trusted Ingress Threat Model

- Novi modul `garmin_ingress_threat_model_v1116.py` poziva raniji v1.1.13 `offline_source_claim_probe` za **24 fiksne, sintetičke ASGI probe**. Ne obrađuje stvarne zahteve, zaglavlja, socket, Garmin API, realne aktivnosti ili partnersku dokumentaciju.
- Testovi uključuju lažne `X-Forwarded-For`, `CF-Connecting-IP`, `Forwarded`, `X-Real-IP`, `True-Client-IP`, mixed-case/multihop/CRLF tvrdnje, neispravan socket peer, lažni signature, OAuth tvrdnju, izmišljeni trusted-edge claim, replay/method override i origin bypass. Ni testni CIDR match nije autentifikacija.
- Nova javna read-only ruta GET `/garmin/ingress/threat-model` ne prikazuje IP adrese niti vrednosti zaglavlja. Novi 20. privatni MCP `get_synthetic_ingress_threat_model` zahteva postojeći verifikovani principal.
- Očekivani rezultat sintetičke laboratorije: `LAB_PASS` 24/24 za uspešno **odbijanje** lažnih tvrdnji; `trusted_edge_client_origin_verified=false`, `official_garmin_sender_mechanism_verified=false`, `garmin_sender_evidence_gates_verified=0/6`, `production_readiness=BLOCKED`.
- Svi prethodni `garmin/push/*` POST handleri i dalje odbijaju prijem sa HTTP 503. Nema novih Neon/D1 migracija, Cloudflare deploya, podešavanja okruženja, AI deljenja, realnih Garmin podataka ili automatskog retry-ja.

## Kriterijumi za potvrdu

1. Puna GitHub Actions Python/Edge/OAuth regresija mora biti PASS pre merge-a.
2. Nakon odobrenog merge-a potvrditi `/healthz` na v1.1.16, GET `/garmin/ingress/threat-model` sa `LAB_PASS` 24/24 i `production_readiness=BLOCKED`.
3. GarminAI MCP Refresh Tools: očekivati 20 alata. Pozvati `get_synthetic_ingress_threat_model` isključivo read-only; tražiti `authenticated_mcp=true`, `subject_scoped=true`, 24/24 i `BLOCKED`.
4. Zvanična Garmin sender autentifikacija, validated trusted edge, trajni live ACK/rok i ugovorne saglasnosti ostaju posebni nerešeni uslovi.

**Stalna pravila:** 0 EUR dodatnih troškova; diferencijalni ZIP <100 fajlova; bez real Garmin push-a, stvarnih aktivnosti, automatskog retry-ja, AI deljenja, tajni i migracija.

---

## Istorijski dosije do v1.1.15 (statusi ispod su hronološki)

# GarminAI Public — KANONSKI PROJEKTNI DOSIJE v1.1.15 (RENDER + MCP READ-ONLY POTVRĐENO)

**Datum: 28.11.2026.** Poslednja potvrđena cloud/MCP verzija: **v1.1.15**, u ograničenom offline/read-only opsegu. Realni Garmin webhook i dalje je **BLOCKED**. Istorijski statusi ispod ovog poglavlja više nisu aktuelni.

## Potvrda v1.1.15

- GitHub PR #2 spojen u `main`, commit `a7da28c29f06f5bb328681b1b543f64b248abb3e`; novi `GET /garmin/ingress/ack-lab` i 19. MCP `get_synthetic_ack_preconditions_lab`.
- GitHub Actions run `46142726368`: **368 Python PASS + 210 Python podtestova PASS + 48 Node/Edge PASS + 63 OAuth/browser PASS** (689 ukupno).
- Korisnik je dostavio slike stvarnih Render GET odgovora: `/healthz` pokazuje `status=ok`, `version=1.1.15`, `mode=DEMO_ONLY`; `/garmin/ingress/ack-lab` pokazuje `version=1.1.15`, `mode=OFFLINE_DURABLE_ACK_PRECONDITIONS_LAB`, `status=LAB_PASS`, `synthetic_scenarios=14`, `synthetic_scenarios_passed=14`, `read_only=true`.
- Nakon korisnikovog `Refresh tools`, **direktno iz ovog razgovora** pozvan je autentifikovani 19. MCP `get_synthetic_ack_preconditions_lab`: `version=1.1.15`, `status=LAB_PASS`, 14/14, `subject_scoped=true`, `authenticated_mcp=true`. Ovaj poziv nije nezavisno čitao Neon.
- U svim laboratorijskim scenarijima `production_ack_authorized=false`. Zamišljeni cutoff od 12 logičkih tick-ova **nije Garmin-ov zvanični ACK rok**.
- Očekivane zaštite: `production_readiness=BLOCKED`, `private_live_beta_authorized=false`, `live_garmin_push_enabled=false`, `real_garmin_activities_used=false`, `ai_data_sharing_enabled=false`, `automatic_retry_enabled=false`, šest Garmin sender evidence kapija 0/6.
- **Nije obavljeno:** novi Neon/D1 upis, nezavisna Neon verifikacija za v1.1.15, stvarni Garmin sender authentication ili live ACK/SLA test, Cloudflare deployment, migracija ili uključivanje produkcije.

## Dalje

Za dalji razvoj potreban je dokaz o zvaničnom Garmin partnerskom mehanizmu autentifikacije pošiljaoca i pouzdanom edge poreklu, uz zasebno rešavanje Render Free cold-start/deadline i uslova korišćenja/AI deljenja. Mogući v1.1.16 korak: sintetički threat-model za trusted ingress i negativni testovi spoofing-a; sam po sebi ne verifikuje Garmin potpis niti otvara live prijem. Nema promene bilo čega bez odobrenog plana.

**Stalna ograničenja:** 0 EUR dodatnih troškova, diferencijalni ZIP <100 fajlova, bez realnih Garmin aktivnosti, live push-a, AI deljenja, automatskog retry-ja, tajni, migracija ili cloud konfiguracionih promena bez posebnog dogovora.

---

## Istorijski dosije do v1.1.15 (stara poglavlja čitati kao hronologiju)

# GarminAI Public — KANONSKI PROJEKTNI DOSIJE v1.1.15 (KOD NA PREGLEDNOJ GRANI, NIJE DEPLOYOVAN)

**28.11.2026** — Poslednja cloud/MCP potvrđena verzija je **v1.1.14**, u read-only obimu. Produkcioni Garmin prijem `BLOCKED`. v1.1.15 nije potvrđen na Renderu ili MCP-u.

## Novi v1.1.15 Offline Durable ACK Preconditions Lab

- `garmin_ack_lab_v1115.py`: 14 determinističkih sintetičkih scenarija sa izolovanim MockD1 skladištem, sha256 digestom i logičkim cutoff-om od 12 izmišljenih tick-ova. To nije zvaničan Garmin rok niti realan DB durability test.
- Sintetički testovi proveravaju pozitivni ACK kandidat SAMO posle mock commit + odgovarajućeg readbacka + ispunjenog logičkog cutoff-a; idempotentnost; konflikt digesta; odsustvo sender/owner/payload preduslova; rollback; commit failure; readback fail; simulated timeout pre i posle commita.
- Javna GET ruta `/garmin/ingress/ack-lab` i 19. autentifikovani MCP `get_synthetic_ack_preconditions_lab` izračunavaju samo in-memory rezultat, bez upisa ili mreže. Sedam Garmin push POST ruta ostaju blokirane (503).
- Nema novih Neona, Cloudflare, D1 migracija ili deploya, tajni, env promena, stvarnih Garmin aktivnosti, AI deljenja ili auto retry-ja.
- Svih šest Garmin sender evidence kapija ostaje `PENDING`. Nikakav laboratorijski PASS ne dozvoljava stvarni Garmin push.

## Kriterijumi verifikacije

GitHub Actions full Python + Edge + OAuth testovi moraju biti PASS pre spajanja. Nakon odobrenog merge-a: Render `/healthz` 1.1.15, `/garmin/ingress/ack-lab` `LAB_PASS`, 14/14; potom ChatGPT Refresh tools i 19. MCP read-only poziv. Cloud status ostaje `BLOCKED`.

**Stalna pravila:** 0 EUR novih troškova, diferencijalni ZIP <100 fajlova, bez real Garmin push/aktivnosti i AI deljenja.

---

## Istorijski dosije v1.1.14 i ranije (statusi unutar njega su istorijski)

# GarminAI Public — KANONSKI PROJEKTNI DOSIJE v1.1.14 (CLOUD + MCP POTVRĐENO)

**28.11.2026 — Poslednja cloud/MCP potvrđena verzija: v1.1.14, samo u READ-ONLY obimu.** Produkcioni Garmin prijem: `BLOCKED`. Svi prethodni istorijski statusi ispod važe samo za vreme kada su pisani.

## Potvrđeno v1.1.14

- GitHub PR #1 spojen u `main`, squash commit `489c4f58249fe65e5bcc8d933aab5456cedd5d7f`, sa novom HTTP rutom `GET /garmin/ingress/sender-evidence` i 18. privatnim MCP alatom `get_garmin_sender_evidence_contract`.
- GitHub Actions CI run `46141726718`: **347 Python PASS + 160 podtestova PASS + 48 Edge/Node PASS + 63 OAuth/browser PASS** (dva non-blocking dependency deprecation upozorenja); offline/sintetički.
- Korisnik je dostavio screenshotove: `GET /healthz` v1.1.14, `status=ok`, `mode=DEMO_ONLY`; `GET /garmin/ingress/sender-evidence` v1.1.14, `read_only=true`, `status=REVIEW_REQUIRED`, `production_readiness=BLOCKED`.
- Korisnik je u **drugom ChatGPT razgovoru** pozvao 18. MCP `get_garmin_sender_evidence_contract`; dostavljeni rezultat potvrđuje verziju v1.1.14, `REVIEW_REQUIRED`, `OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED`, šest `PENDING` dokaznih kapija, `subject_scoped=true` i MCP autentifikaciju. Ova sesija nije nezavisno ponovila taj novi MCP poziv.
- Zaštite: `garmin_push_enabled=false`, `private_live_beta_authorized=false`, `real_garmin_activities_used=false`, `ai_data_sharing_enabled=false`, `automatic_retry_enabled=false`, `operator_synthetic_test_flags_disabled=true`, `cloudflare_worker_scope=SYNTHETIC_ONLY`.
- Ovaj v1.1.14 MCP audit **nije nezavisno ponovo čitao Neon** i nije inicirao nikakav upis, live webhook, ili realne Garmin aktivnosti.

## Šest dokaznih kapija — 0/6, sve PENDING

`GARMIN_PUSH_PARTNER_AUTH_MECHANISM_DOCUMENTED`, `TRUSTED_EDGE_CLIENT_ORIGIN_VALIDATED`, `GARMIN_SENDER_AUTHENTICATED_END_TO_END`, `DURABLE_LIVE_ACK_DEADLINE_TESTED`, `GARMIN_USER_OWNERSHIP_AND_CONSENT_BOUND`, `GARMIN_CONTRACT_AI_SHARING_REVIEW_COMPLETED`.

Aktivni produkcioni blokatori: nepoznata Garmin sender autentifikacija, Render Free cold-start/deadline, nedokazan javni durable ACK tok, Garmin ugovorna ograničenja za AI i deljenje sa trećim stranama. Nema uključivanja Garmin Endpoint Configuration bez zvanične partnerske specifikacije i posebnog odobrenja.

## v1.1.15 — predlog sledeće iteracije (NIJE IMPLEMENTIRANO)

`OFFLINE_DURABLE_ACK_PRECONDITIONS_LAB`: sintetički testovi odbijanja ACK-a bez potvrđenog storage commita/readback, zaštite od duplikata i konfliktnih digesta, rollback-a i modeliranih kašnjenja. Ne tvrdimo da sintetički timing rešava stvarni SLA ili da poznajemo Garmin webhook auth protokol. Bez novih migracija, Cloudflare deploya, env promena ili live Garmin POST-a. Detalji: `public/docs/V1115_ACK_OFFLINE_PLAN_SR.md`.

**Nepregovariva pravila:** 0 € dodatnih troškova, diferencijalni ZIP <100 fajlova, bez stvarnih Garmin aktivnosti, automatskog retry-ja, live push-a, AI deljenja, tajni ili promene Cloudflare/Neon infrastrukture bez dogovora.

---

## Istorijski dosije (statusi ispod su prevaziđeni)

# GarminAI Public — KANONSKI PROJEKTNI DOSIJE v1.1.14 (KOD PRIPREMLJEN, NIJE DEPLOYOVAN)

**Datum:** 28.11.2026. Poslednja stvarno potvrđena cloud/MCP verzija **v1.1.13**. Lokalna nadogradnja v1.1.14 je **predlog kodnog delta paketa sa bezbednim builderom**; nema potvrde stvarnog Render/MCP v1.1.14 testa.

## Cloud i MCP potvrđeno (v1.1.13)

- `GET /healthz`: `status=ok`, `version=1.1.13`, `mode=DEMO_ONLY`.
- `GET /garmin/ingress/sender-trust`: `version=1.1.13`, `mode=GARMIN_SENDER_TRUST_EVIDENCE_READ_ONLY`, `production_readiness=BLOCKED`, `sender_authentication_verified=false`.
- Korisnik je izvršio Refresh tools. Novi 17. `get_garmin_sender_trust_audit` pozvan je preko stvarnog GarminAI MCP-a i vratio `REVIEW_REQUIRED`, `OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED`, `subject_scoped=true`.
- `garmin_push_enabled=false`, `real_garmin_activities_used=false`, `ai_data_sharing_enabled=false`, `automatic_retry_enabled=false`, `operator_synthetic_test_flags_disabled=true`.
- Sintetički v1.1.12 baseline je prethodno potvrđen `SYNTHETIC_BASELINE_VERIFIED`, ali ne znači live garmin ready. Javni `/healthz` `garmin_oauth=NOT_CONNECTED` je demo signal, ne konačna ocena privatne OAuth veze.

## v1.1.14 kodni diff — pripremljen, NIJE INSTALIRAN

Posle GitHub povezivanja pregledani su stvarni `main` fajlovi `public/garminai_public/http_server.py`, `public/garminai_public/mcp_oauth_demo.py`, `public/garminai_public/garmin_sender_trust_v1113.py`, prethodni testovi i struktura repozitorijuma.

Nov modul: `public/garminai_public/garmin_sender_evidence_v1114.py` — šest kapija sa preciznim tipovima potrebnih dokaza, bez mogućnosti postavljanja verified iz env/headera. Nova javna GET ruta `/garmin/ingress/sender-evidence`; novi 18. MCP read-only `get_garmin_sender_evidence_contract` na verifikovanom principal-u. HTTP `/healthz` i `/` se po instalaciji menjaju u 1.1.14. Dodata su 23 testa; dva postojeća testa se usklađuju na novu verziju servera. 

Zbog ograničenja trenutnog lokalnog okruženja (nema lokalnog `mcp` paketa i kompletnog repozitorijuma u kontejneru), paket koristi **Build-V1114-Delta.ps1**. Builder čita isključivo četiri konkretna GitHub `main` fajla preko javnog REST API-ja, proverava tačne Git blob SHA vrednosti, primenjuje kontrolisane tekstualne izmene i izdaje **10 punih fajlova za GitHub upload**. Nikad ne piše u remote GitHub. Ako se polazni fajl promeni, STOP pre lokalnih upisa. `V1114_START_HERE_SR.md` sadrži Windows instrukcije.

## Sledeći koraci

1. Lokalno izvršiti builder, pa regression testove nad potpunim repo checkoutom; korisnik potvrđuje rezultate.
2. Upload `ready-v1114/public` delte u `zbedic-tron/garminai`, pod identičnim putanjama, Commit. Nema Cloudflare/D1/Neon/env promena.
3. Render `/healthz` potvrda `1.1.14`, `/garmin/ingress/sender-evidence` `BLOCKED`.
4. `Refresh tools` — očekuje se **18**, pozvati samo `get_garmin_sender_evidence_contract` read-only. Nema novih upisa, retry-ja ni Garmin aktivnosti.
5. Zvanična partnerska Garmin push sender autentifikacija, pouzdan edge, live ACK rok i ugovorna AI pravila ostaju nezavisni blokatori; ne uključivati Garmin Endpoint Configuration.

## Nepregovariva pravila

**0 € dodatnih troškova**; ZIP <100 fajlova; nema stvarnog Garmin push-a, AI deljenja, ingestovanja realnih aktivnosti, migracija, tajni, Cloudflare radova, automatskog retry-ja, ili menjanja postojećeg OAuth. Nikad ne objavljivati poverljive Garmin dokumente, IP opsege ili tokene.

---

# KANONSKI DOSIJE DO v1.1.13 (istorijski kontinuitet)

# GarminAI Public — KANONSKI PROJEKTNI DOSIJE v1.1.13

**Datum:** 28.11.2026. **Poslednji potvrđeni cloud/MCP rezultat je v1.1.12 — `SYNTHETIC_BASELINE_VERIFIED`, `attention=NONE`, `production_readiness=BLOCKED`.** v1.1.13 je pripremljen i lokalno testiran, **nije deployovan** niti je pozvan novi alat.

## Sadašnje potvrđeno stanje

- v1.1.7 stvarni sintetički Cloudflare D1 -> Neon + ACK `PASS`.
- v1.1.8 četiri sintetička recovery scenarija `PASS`, v1.1.9 read-only observability `PASS`.
- v1.1.10 nezavisni Neon RLS read-only: `VERIFIED_ACKED`, `neon_independently_queried=true` za v1.1.8 fikcioni događaj.
- v1.1.11 četiri sintetička monitor scenarija `PASS`, `ACKED_SYNTHETIC`, tri claim pokušaja, istorija neuspeha, svi flagovi potom vraćeni na 0.
- **v1.1.12 potvrđeno na Renderu i GarminAI MCP**: `/healthz` v1.1.12, public operational route `BLOCKED`, 16. alat `get_synthetic_operational_readiness` vratio `status=OK`, `operational_state=SYNTHETIC_BASELINE_VERIFIED`, `attention=NONE`, `previous_recovery_fixture_integrity=VERIFIED_ACKED`, `previous_recovery_neon_independently_queried=true`, `monitor_fixture_d1_delivery=ACKED_SYNTHETIC`, `monitor_d1_claim_attempts=3`, `operator_synthetic_test_flags_disabled=true`. Dva fikciona događaja su **različita**, monitor v1.1.11 nije nezavisno Neon-auditovan.
- Privatna beta i produkcija nisu odobrene. Autentifikacija Garmin pošiljaoca, Render Free cold-start/deadline, potvrda trajnog live webhook prijema, Garmin ugovor i AI deljenje — sve nerešeno.

## v1.1.13 — lokalno spremno, nije deployovano

**Garmin Sender Trust & Ingress Security Audit.** Novi 17. MCP `get_garmin_sender_trust_audit` (read-only; zahteva verifikovani Neon/OAuth principal) i javna konfiguraciona ruta `GET /garmin/ingress/sender-trust` (bez privatnih podataka). `healthz` i naslovna verzija 1.1.13. Formalizovano je šest provera dokaza bez tvrdnje o stvarnom Garmin potpisu. `offline_source_claim_probe` tretira spoofed proxy i HTTP zaglavlja i testni socket-CIDR match kao **nedovoljan** dokaz; uvek `BLOCKED`. Nema nove Garmin push POST rute, novih migracija, Cloudflare deploya, secrets, background taskova ili AI deljenja.

**Lokalni testovi:** 324 Python PASS + 152 podtesta; 59 Node Edge PASS; 63 Node browser/OAuth PASS. Svi testovi sadrže samo fikcione podatke. Lokalni `mcp` runtime nije podignut; nema realnog v1.1.13 Render/MCP rezultata.

## Sledeći korak za korisnika

1. ZIP `GarminAI-Public-v1.1.13-Sender-Trust-Ingress-Audit-Delta.zip`, ispod 100 fajlova. Upload izmenjenih `public/` fajlova u isti GitHub repo `zbedic-tron/garminai`, pod istim putanjama, Commit. **Ne menjati Cloudflare/Neon niti Render env.**
2. Proveriti `/healthz` na `1.1.13` i `/garmin/ingress/sender-trust` na `production_readiness=BLOCKED`, `sender_authentication_verified=false`.
3. `Refresh tools`, očekuje se 17 alata. Pozvati isključivo `get_garmin_sender_trust_audit` read-only; proveriti `REVIEW_REQUIRED` i `OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED`.
4. Tek zatim, zasebno, utvrditi stvarni Garmin partnerski webhook auth i odgovarajući model pouzdane Cloudflare mreže. Bez dokumentovanog protokola i odobrenog ugovora **ne aktivirati** Garmin Endpoint Configuration.

## Nepregovariva pravila

**0 € dodatnih troškova**, bez upgrade-a ili kartice bez odobrenja. **Ne čitati, ingestovati ili deliti stvarne Garmin aktivnosti.** Ne uključivati live push, real webhook, automatski retry, testne flagove ili AI deljenje. Ne objavljivati Garmin privatne CIDR-ove, tokene ili ugovor u GitHub-u. Uvek završiti diferencijalnim ZIP-om sa manje od 100 fajlova i ovim ažuriranim dosijeom.

**Detalji nove verzije:** `docs/V1113_SENDER_TRUST_AUDIT_SR.md`. **Starije informacije ispod su istorija i mogu sadržati stare statusne datume.**

---

# ISTORIJSKI DOSIJE DO v1.1.12 (ZA REFERENCU; STATUSI MOGU BITI PREVAZIĐENI)

# GarminAI Public — KANONSKI PROJEKTNI DOSIJE v1.1.12

**Datum:** 28. novembar 2026. **Poslednja stvarno potvrđena cloud etapa: v1.1.11 — PASS.** **v1.1.12 je lokalno kompletiran i testiran, NIJE deployovan niti pozivan kroz stvarni MCP** u trenutku pakovanja. Čitati ovaj prvi deo; stari istorijski dosije ispod sadrži ranije datume i tadašnje statuse koji više nisu aktuelni.

## 1. Potvrđeno stanje do 28.11.2026.

- **v1.1.7:** Stvarni Cloudflare D1 → Neon sintetički MCP tok `PASS`, ACK nakon Neon commita, idempotentnost. Garmin real push nije uključen.
- **v1.1.8:** 4 sintetička scenarija `SIMULATE_RENDER_DELAY`, `SIMULATE_NEON_UNAVAILABLE`, `SIMULATE_D1_ACK_UNAVAILABLE`, `RECOVER` — svi `PASS`; D1 završio `ACKED_SYNTHETIC`, 3 claim pokušaja.
- **v1.1.9:** Privatni `get_synthetic_delivery_observability` read-only `PASS`, potvrđen `ACKED_SYNTHETIC`, 3 pokušaja. Nije nezavisno čitao Neon.
- **v1.1.10:** Privatni `get_synthetic_delivery_integrity` read-only: `status=VERIFIED_ACKED`, `neon_receipt_state=MATCHED`, `neon_independently_queried=true`, `receipt_consistent=true`, `attention=NONE`. Ovo proverava fiksni **v1.1.8** sintetički događaj u Neonu pomoću postojećeg `garminai_app` i FORCE RLS.
- **v1.1.11:** Korisnik je izvršio Cloudflare `Install-Monitor-V1111.ps1 -Deploy`; terminal: `PASS: Existing synthetic Cloudflare Worker upgraded with v1.1.11 monitor. BRIDGE_TOKEN and LAB_TOKEN: UNCHANGED; existing D1 preserved.` Render verzija `1.1.11`. Privatni MCP read-only: prvobitno `NOT_STARTED`. Nakon posebnog odobrenja operator flag=1, **sva 4** sintetička scenarija `SEED_PENDING`, `SIMULATE_NEON_UNAVAILABLE`, `SIMULATE_ACK_UNAVAILABLE`, `RECOVER` vratila su očekivane rezultate, oporavak `PASS`, `neon_duplicate_prevented=true`, `d1_acknowledged=true`, D1 završio `ACKED_SYNTHETIC`, `d1_claim_attempts=3`, `remaining_attempts=1`, istorija kodova sim grešaka, `attention=NONE`. Korisnik je zatim vratio Render testni flag i uradio Refresh tools; naknadni **read-only** MCP ponovo potvrdio isti D1 status. **Nismo nezavisno uradili Neon SELECT za v1.1.11 monitor fixture**; njegov Neon commit potvrdio je operativni MCP `RECOVER` rezultat.
- Ne prikazivati v1.1.11 kao da još nije deployovan: istorijski dosije ispod ima zastareli datum-status. **Trenutni potvrđeni kraj je v1.1.11.**

## 2. Šta je novo u v1.1.12 (samo lokalno testirano)

**Synthetic Delivery Operational Readiness** = strogo read-only operativna kontrolna lista za fiktivne uzorke. `garminai_public/garmin_operational_readiness_v1112.py`:

- Nova javna konfiguraciona GET ruta `/garmin/ingress/operational-readiness` (bez D1/Neon upita i korisničkih detalja), `/healthz` vraća `1.1.12`.
- Novi **16. MCP alat** `get_synthetic_operational_readiness`, bez argumenata, zahteva verifikovani Neon/OAuth principal; samo read-only pozivi ka postojećim proverama `integrity_for_principal` i `monitor_for_principal`. Ne izvodi `seed`, `claim`, `ack`, `fail`, retry, Garmin API pozive niti menja baze.
- Preporučeni rezultat *ukoliko je postojeće stanje ostalo isto*: `operational_state=SYNTHETIC_BASELINE_VERIFIED`, `previous_recovery_fixture_integrity=VERIFIED_ACKED`, `previous_recovery_neon_independently_queried=true`, `monitor_fixture_d1_delivery=ACKED_SYNTHETIC`, `monitor_neon_independently_queried=false`, `production_readiness=BLOCKED`, `private_live_beta_authorized=false`. **Nije potvrđeno dok se ne pozove stvarni MCP v1.1.12.**
- Sintetički „verified“ proverava DVA RAZLIČITA primerka. **Ne tvrdi** da je Neon provera v1.1.8 automatski verifikovala v1.1.11 monitor red. `SYNTHETIC_BASELINE_VERIFIED` nije globalni queue/SLA status, live sender autentifikacija ili dozvola za AI deljenje.
- Kontroliše `GARMINAI_PUSH_REHEARSAL_STAGING_ENABLED`, `GARMINAI_EDGE_BRIDGE_STAGING_ENABLED`, `GARMINAI_EDGE_RECOVERY_STAGING_ENABLED`, `GARMINAI_EDGE_RELIABILITY_STAGING_ENABLED`, `GARMINAI_EDGE_MONITOR_STAGING_ENABLED`: svi moraju biti `0` ili nepostojeći; takođe odsustvo legacy `GARMINAI_GARMIN_PUSH_ENABLED` zahteva. U suprotnom privatni audit neće kontaktirati daljinske servise; vraća `OPERATOR_CONFIG_REVIEW_REQUIRED`. Nepoznata ili kontradiktorna D1/Neon stanja daju `INDETERMINATE`/`REVIEW_REQUIRED`, nikad lažni `PASS`.
- Svaki odgovor čuva `production_readiness=BLOCKED`, `private_live_beta_authorized=false`, Garmin push, aktivnosti, AI i automatski retry isključene. Četiri postojeća produkciona blokatora iz v1.1.4 ostaju nepromenjena.
- **Nema** Cloudflare Worker/Neon/D1 migracija, novih resursa, promena tokena ili Render Environment zahteva; samo diff ZIP u postojeći GitHub → Render deploy → Refresh tools.

**Lokalni testovi:** 309 Python testova / 123 podtesta, 59 Edge Node testova, 63 OAuth/browser simulacije (7+8+31+17). Python `mcp` paket nije dostupan u lokalnoj proveri, pa nije testiran kompletan ASGI/MCP runtime. Nema obavljenog stvarnog v1.1.12 cloud testa.

## 3. Tačan sledeći korak

1. Korisnik raspakuje **samo v1.1.12 diff ZIP** sa putanjama `public/...`, prekopira menjane fajlove preko postojećeg GitHub `zbedic-tron/garminai` projekta i napravi commit. Budžet 0 EUR. Ne šaljati poverljive konfiguracije.
2. Render Free health `https://garminai-public-demo.onrender.com/healthz` → version 1.1.12. Konfiguracija `https://garminai-public-demo.onrender.com/garmin/ingress/operational-readiness` → mode `SYNTHETIC_OPERATIONAL_CONFIG_READ_ONLY`, `production_readiness=BLOCKED`, `operator_synthetic_test_flags_disabled=true` ako su test flagovi isključeni.
3. ChatGPT GarminAI MCP → Refresh tools (**16**). Pozvati **samo** `get_synthetic_operational_readiness`. Kopirati rezultat koji ne sadrži secrets ili ID-ove. Ako `REVIEW_REQUIRED` / `INDETERMINATE`, prvo dijagnostikovati, bez novih write operacija.
4. Ni jedan drugi korak nije potreban: **NE** instalirati Cloudflare, ponavljati D1/Neon migracije, setovati flags na 1, izvršavati sintetičke write/retry ili menjati Garmin Endpoint Configuration.

## 4. Trajna pravila i live prepreke

- **0 € dodatnih troškova**, samo Render Free + Cloudflare Workers Free D1 + Neon free; STOP pre bilo kakvog zahteva za karticu, upgrade ili prekomerne potrošnje.
- Nema stvarnih Garmin aktivnosti u MCP/ChatGPT niti AI deljenja; Garmin push Endpoint Configuration nije aktiviran, stvarni `/garmin/push/*` odgovara 503. Auth za realnog pošiljaoca, cold-start/rok prijema, trajni ACK za live push i ugovorna AI/third-party pravila nisu rešeni. Nijedan sintetički PASS ne otklanja ove prepreke.
- `GARMINAI_EDGE_BRIDGE_TOKEN`, `LAB_TOKEN`, `DATABASE_URL`, Neon `garminai_app` FORCE RLS, `wrangler.toml`, OAuth link i zasebni privatni plugin ostaju nepromenjeni. Nikad ih ne slati kroz chat, ZIP ili javni URL.
- Diferencijalni ZIP <100 fajlova. Korisnik želi gotov paket, ne ručno krpljenje izvornog koda.
- Budući razvoj: nezavisna provera integriteta v1.1.11 Neon fixture, kontrola produkcione Garmin sender autentičnosti uz dozvolu i koncept pouzdane background isporuke **odvojeno**; ne improvizovati live push.

## 5. Dokumentacija i status istorije

Ovaj fajl je kanonski zapis; više detalja u `public/docs/V1112_OPERATIONAL_READINESS_SR.md` i korenskom `V1112_START_HERE_SR.md`. Istorijski v1.1.11 dosije ispod je sačuvan radi sledljivosti; **njegove stare tvrdnje o nepotvrđenom deploymentu su prevaziđene**.

---

# ISTORIJA DO v1.1.11 (zadržano, pojedini statusi su zastareli)

# GarminAI Public — KANONSKI PROJEKTNI DOSIJE v1.1.11

**Datum pripreme:** 28. novembar 2026. **Poslednje stvarno potvrđeno stanje u korisnikovom Render/Cloudflare/Neon okruženju: v1.1.10 PASS.** v1.1.11 je **pripremljen, lokalno testiran i zapakovan**, ali **NIJE deployovan** niti je bilo stvarnih udaljenih v1.1.11 operacija. Ne tvrdimo drugačije.

## 1. Poslednji stvarno potvrđen rezultat — 28.11.2026, v1.1.10

Korisnik je na Renderu potvrdio `/healthz` verziju `1.1.10` i konfiguracionu rutu `/garmin/ingress/delivery-integrity` sa `production_readiness=BLOCKED`. GarminAI MCP Refresh tools je uspeo. Zatim smo **direktno pozvali** privatni read-only alat `get_synthetic_delivery_integrity`, koji je vratio:

- `status=VERIFIED_ACKED`, `attention=NONE`, `read_only=true`.
- `d1_delivery_state=ACKED_SYNTHETIC`, `d1_claim_attempts=3`.
- `neon_receipt_state=MATCHED`, **`neon_independently_queried=true`**, `receipt_consistent=true`.
- `subject_scoped=true`; nikakav novi upis ni retry.
- `real_garmin_activities_used=false`, `garmin_push_enabled=false`, `ai_data_sharing_enabled=false`; `production_readiness=BLOCKED`.

Ovo je stvarni dokaz nezavisne RLS read-only Neon provere **jednog v1.1.8 fiktivnog događaja**, ne automatskog rada sa Garmin podacima. Ovde nastavljamo.

## 2. Šta smo pripremili u v1.1.11 (NIJE LIVE)

**Synthetic Delivery Monitoring & Bounded Failure History.** U postojećoj Cloudflare D1 bazi dodaju se ISKLJUČIVO `lab_monitor_v1111` i `lab_monitor_history_v1111` putem `schema_monitor_v1111.sql`. Odvojeni su od postojećih ranijih redova, naročito v1.1.8 `ACKED_SYNTHETIC`. **Nema Neon migracije, novih Cloudflare resursa ili rotacije tajni.**

- Jedan HMAC-pseudonimizovan v1.1.11 fiktivni događaj po verifikovanom korisniku, bez stvarnih Garmin aktivnosti u Cloudflare-u.
- **Atomski limit u D1:** najviše četiri `claim` zahtevа po događaju. `D1.batch` upisuje broj pokušaja i kod u ograničeni dnevnik, a `claim_accepted` potvrđuje da li je konkretni UPDATE prošao (dozvoljen 4. pokušaj, odbijen 5.). Nema background ponavljanja.
- Kôd-only redovi `SEED`, `CLAIM`, `FAIL`, `ACK`, najviše deset redova po događaju; MCP vraća poslednjih šest. Dozvoljene dve **simulirane** greške: `SIMULATED_NEON_UNAVAILABLE`, `SIMULATED_D1_ACK_UNAVAILABLE`; ne čuvaju se realni exception stringovi niti tokeni.
- `age_bucket` je **starost fiktivnog D1 reda od njegovog kreiranja**, a ne dokaz vremena dostave. `PENDING` preko 30 min označava `PENDING_AGED_REVIEW`, iscrpljen pokušaj `ATTEMPT_LIMIT_REACHED`.
- Novi 14. MCP `get_synthetic_delivery_monitor` **read-only**; 15. MCP `run_synthetic_delivery_monitor_scenario` radi samo sa `confirmation=RUN_SYNTHETIC_MONITOR_V1111` i Render `GARMINAI_EDGE_MONITOR_STAGING_ENABLED=1` (inače 0). Scenariji: `SEED_PENDING`, `SIMULATE_NEON_UNAVAILABLE`, `SIMULATE_ACK_UNAVAILABLE`, `RECOVER`. Poslednja dva koriste samo novu unapred fiksiranu fikcionu Neon inbox stavku; ACK tek nakon potvrđenog upisa.
- Nova javna Render GET ruta `/garmin/ingress/delivery-monitor` je samo konfiguraciona, bez podataka o korisnicima. Worker GET `/_lab/monitor/status` je samo health konfiguracija. Stvarni korisnički status isključivo preko autentifikovanog MCP.

**Lokalna verifikacija:** 296 Python testa i 104 podtesta PASS, 59 Edge Node testova PASS (uključujući stvarno izvršavanje SQL protiv lokalne SQLite), 63 OAuth/browser simulacije PASS. Python `mcp` runtime nije lokalno dostupan, PowerShell skripta nije pokrenuta na Windowsu; nijedan Cloudflare/Render/Neon udaljeni test v1.1.11 nije izveden.

## 3. Bezbedan sledeći korak za korisnika

1. Raspakovati `GarminAI-Public-v1.1.11-Synthetic-Delivery-Monitor-Delta.zip` preko postojećeg projekta, sa `public/` putanjama. Diferencijalni ZIP <100 fajlova. Lokalno Cloudflare okruženje: `D:\Downloads\GarminAI-Public-v1.1.6\public\edge_lab_v116` — čuvati postojeći `wrangler.toml`.
2. Korisnik izvršava `Install-Monitor-V1111.ps1 -Deploy` uz potvrde `FREE` i `SYNTHETIC`. Skripta dodaje 2 tabele u **postojeći** D1 i deployuje samo synthetic Worker; ne pokretati stari `Setup-Cloudflare-Free.ps1`.
3. GitHub `zbedic-tron/garminai` → upload promenjenih `public/` fajlova i Commit → Render Free health `1.1.11`.
4. `GET /garmin/ingress/delivery-monitor` treba da bude `BLOCKED`, sa `operator_synthetic_test_enabled=false`. Refresh GarminAI MCP (ukupno 15 alata), pozvati **samo** read-only `get_synthetic_delivery_monitor`; očekivano `NOT_STARTED` (nov v1.1.11 događaj, stare isporuke netaknute).
5. **Tek posle potvrde korisnika** za simulirane upise: staviti novi flag privremeno na 1, pozvati četiri navedena scenarija, vratiti flag na `0`. Nije unapred garantovan PASS; rezultat će potvrditi korisnikov cloud.

## 4. Trajna pravila

- **0 € dodatnih troškova.** Postojeći Cloudflare Workers Free + D1, Render Free, Neon besplatno. Ako servis zahteva karticu ili upgrade, STOP.
- Garmin Endpoint Configuration **ne uključivati**, produkcioni `/garmin/push/*` ostaje 503; nema realnog sender authentication niti AI dozvola. Ne aktivirati Garmin aktivnosti u MCP/ChatGPT.
- `LAB_TOKEN` i `BRIDGE_TOKEN` ostaju netaknuti, ne šalju se u razgovor, ne ulaze u ZIP, kao ni `wrangler.toml`. `DATABASE_URL`, RLS FORCE i OAuth link se ne menjaju.
- Svi stari operatorski flag-ovi 0, novi `GARMINAI_EDGE_MONITOR_STAGING_ENABLED` 0 osim eksplicitno odobrenog sintetičkog testa.
- Ovo nije monitoring produkcionih isporuka, nije opšti queue/scheduler, ne prikazuje sve korisnike, ne garantuje Garmin rok od 30 s.
- Garmin Starter je push-only; potvrde pošiljaoca, SLA i Garminova pravila o AI deljenju su nezavisni otvoreni blokatori live bete.

## 5. Raspoloživa dokumentacija

- Korenski `V1111_START_HERE_SR.md` — detaljan postupak instalacije, PS komande, testni scenariji.
- `public/docs/V1111_SYNTHETIC_DELIVERY_MONITOR_SR.md` — granice SQL evidencije, retry semantika, privatnost.
- Ovaj `public/docs/PROJECT_CONTINUITY_SR.md` — kanonsko stanje za budući thread.
- Ranije verzije (v1.1.6–v1.1.10) opisane su u istorijskim delovima niže. **Tamošnji nazivi „trenutno“ nisu aktuelni; ovaj prvi odeljak ima prednost.**

---

# ISTORIJA (niže se nalaze prethodni statusi, NE smatraju se aktuelnim)

# GarminAI Public — KANONSKI DOSIJE v1.1.10 (lokalno pripremljeno, nije još instalirano)

**Datum:** 28.11.2026. **Poslednja korisnički potvrđena verzija: v1.1.9 read-only observability PASS.** v1.1.10 je kompletiran i lokalno testiran, ali **nije objavljen na Renderu, ni testiran na pravom Neonu**. Prethodni naslov u istorijskom tekstu ispod koji tvrdi „v1.1.9 nije instaliran“ jeste zastareo: korisnik je naknadno potvrdio `get_synthetic_delivery_observability`.

## Potvrđeno stanje na 28.11.2026.

1. Korisnik je preko GarminAI MCP pozvao `get_synthetic_delivery_observability` — **read-only PASS**: D1 `ACKED_SYNTHETIC`, ACK `true`, tri claim pokušaja, preostala tri dozvoljena ručna pokušaja, ali **retry isključen**, nema automatskog retry-a, `attention=NONE`, `production_readiness=BLOCKED`, `neon_independently_queried=false`. Nije izvršen dodatni upis.
2. Ranije su kroz v1.1.8 potvrđena sva četiri sintetička recovery scenarija i završni D1 `ACKED_SYNTHETIC`; v1.1.7 sintetički D1 → Neon → ACK takođe PASS.
3. Render testni operator flags ostaju isključeni; nema realnog Garmin push-a, stvarnih Garmin aktivnosti u AI ili promena licenci.
4. GitHub: `zbedic-tron/garminai`, kod u `public/`. Render Free: `https://garminai-public-demo.onrender.com`. Cloudflare Worker Free: `https://garminai-synthetic-edge-v116.zbedic.workers.dev`, postojeća D1 baza. Neon `garminai_app` + FORCE RLS + postojeća SQL migracija 005.

## Šta je novo i samo lokalno potvrđeno u v1.1.10

- 13. privatni MCP alat `get_synthetic_delivery_integrity`, **samo čitanje** postojeće sintetičke D1 evidencije i **nezavisna Neon SQL verifikacija** jednog fiksnog testnog reda.
- Read-only transakcija + provera role/RLS i sadržaja/digesta; javni `/garmin/ingress/delivery-integrity` je konfiguracioni status bez korisničkih zapisa.
- **286 Python testova + 104 podtesta**, 50 JavaScript Edge testova, 63 OAuth/browser simulacije PASS. Fizički cross-cloud v1.1.10 nije još proveravan; `mcp` paket nije dostupan za lokalni ASGI startup.
- **Nema** novih Neon ili D1 šema, migracija, Cloudflare deploy-a, Render env promena ili tajni. Samo GitHub delta + Render deploy, potom Refresh tools, GET health/config, read-only MCP provera.

**Očekivani, ali nepotvrđeni MCP rezultat v1.1.10:** `VERIFIED_ACKED`, `d1_delivery_state=ACKED_SYNTHETIC`, `neon_receipt_state=MATCHED`, `neon_independently_queried=true`, `d1_claim_attempts=3`. Ako rezultat odstupa, nema auto-popravke ili retry-a; najpre bezbedna analiza.

## Kritična pravila (ne menjati)

- **0 € dodatnih troškova.** Samo besplatni planovi; diferencijalni ZIP <100 fajlova, bez prepisivanja celog GitHub projekta.
- Stvarni Garmin push endpointi ostaju `503`; **NE** uključivati Garmin Endpoint Configuration. Stvarni podaci ne ulaze u ChatGPT ili Cloudflare; AI deljenje nije omogućeno.
- Ne rotirati `LAB_TOKEN`/`BRIDGE_TOKEN` niti menjati `DATABASE_URL`, Neon RLS, dozvole, OAuth povezivanje ili lokalne `wrangler.toml` fajlove.
- Pravi Garmin sender authentication, rokovi prijema i AI/licencna usklađenost ostaju otvoreni blokatori live bete.
- Ne zamišljati da trenutna v1.1.8 D1 šema ima zapamćenu istoriju pojedinačnih grešaka, automatsku isporuku ili vreme poslednjeg ACK-a.

## Tačan sledeći korak

Kada korisnik odobri deployment: raspakovati `GarminAI-Public-v1.1.10-Synthetic-Delivery-Integrity-Delta.zip` uz očuvanje postojeće strukture `public/`, commit, proveriti `/healthz` = 1.1.10, `GET /garmin/ingress/delivery-integrity` = 1.1.10/`BLOCKED`, `GarminAI MCP → Refresh tools` (13), **jedino** `get_synthetic_delivery_integrity` (read-only). Ne pokretati nikakav write/retry. Svaku neusaglašenost posebno dijagnostikovati bez baze ili konfig promena. Koristiti `V1110_START_HERE_SR.md` i `docs/V1110_SYNTHETIC_DELIVERY_INTEGRITY_SR.md`.

---

# ISTORIJA / STARIJI DOSIJE (datumi i statusi iz tih delova mogu biti zastareli)

# GarminAI Public — KANONSKI DOSIJE v1.1.9 (pripremljeno, deployment još nije potvrđen)

**Stanje potvrđeno od korisnika pre ovog paketa:** v1.1.8, četiri stvarno izvršena sintetička MCP recovery testa PASS, završni status `ACKED_SYNTHETIC`, D1 brojač pokušaja 3. Render operator flag `GARMINAI_EDGE_RECOVERY_STAGING_ENABLED` korisnik je vratio na `0`. **v1.1.9 je pripremljen i lokalno testiran, ali nije još instaliran na Render ili potvrđen u ChatGPT MCP-u.**

## Šta donosi v1.1.9

- Privatni MCP `get_synthetic_delivery_observability`: samo stanje v1.1.8 D1 događaja za verifikovani Neon subject, `d1_claim_attempts`, `d1_acknowledged`, preostali broj *ručno dopuštenih* pokušaja, redigovana procena potrebe za intervencijom; nema korisničkog identifikatora, sadržaja, URL-ova ni tajni. Čitanje ne zahteva novi operator flag.
- MCP `run_synthetic_delivery_safe_retry`: **opciono** ručno ponavljanje postojećeg *PENDING* sintetičkog događaja, uz `confirmation=RUN_SYNTHETIC_SAFE_RETRY` i `GARMINAI_EDGE_RELIABILITY_STAGING_ENABLED=1`. `ACKED_SYNTHETIC` vraća `ALREADY_ACKNOWLEDGED`, bez Neon upisa ili D1 `claim`. Nedostajući događaj odbija umesto automatskog kreiranja. Aplikacioni limit je šest pokušaja (nije atomski D1 quota i nije bezbednost protiv konkurentnih operatora). Ovaj put ostaje isključen po podrazumevanom stanju.
- Read-only GET `/garmin/ingress/delivery-observability` prikazuje samo bezbedne konfiguracione zastavice. Ne izlaže D1 ili Neon stanje.
- **Nema nove D1 ili Neon šeme**, nema Cloudflare redeploya, novih korisničkih tajni, rotacije `BRIDGE_TOKEN`/`LAB_TOKEN`, background scheduler-a ili ulaznog Garmin webhook-a.
- Već postojeći v1.1.8 D1 zapis je ACKED: *najbolji prvi test je samo read-only MCP poziv*. Nema razloga paliti novi flag za neuspešan/prazan retry.
- Ne postoje istorijski kod poslednje greške i latencije u v1.1.8 D1 šemi. v1.1.9 **ne izmišlja** te informacije; eksplicitno ih označava kao nedostupne. Automatska isporuka, retention, upozorenja i detaljan dnevnik su odvojeni budući rad.

## Šta sledeće, posle instalacije

1. Preneti **samo delta ZIP** na GitHub (`public/` putanje), commit, zatim proveriti `/healthz` = `1.1.9`.
2. GET `/garmin/ingress/delivery-observability` -> `version=1.1.9`, `production_readiness=BLOCKED`, `operator_manual_retry_enabled=false`.
3. ChatGPT GarminAI MCP → Settings → Manage app → Refresh tools, očekivano 12 alata. Pozvati **samo** `get_synthetic_delivery_observability` i potvrditi očekivani `delivery_state=ACKED_SYNTHETIC`, `d1_claim_attempts=3`, `retry_permitted=false` (ako nema promene D1 zapisa u međuvremenu).
4. **Ne uključivati** `GARMINAI_EDGE_RELIABILITY_STAGING_ENABLED` samo radi testa na već potvrđenom zapisu. Držati ga `0` ili nepostojećim. Ostali operator flags ostaju `0`.
5. Cloudflare `wrangler.toml`, postojeću D1 bazu, Neon migracije 001–005 i Garmin OAuth **ne menjati**.

## Rizici i otvorena pitanja

- Nema garancije stvarne Garmin autentifikacije, live 30s rokova, strogog distribuiranog retry limita, automatske dostave ili dozvoljenog slanja Garmin podataka trećoj AI platformi.
- Cloudflare Worker je izolovana sintetička laboratorija, nije Garmin Endpoint Configuration destinacija.
- Koristiti samo besplatne planove, dodatni budžet 0 €, diferencijalne ZIP-ove <100 fajlova, nikad ne objavljivati tajne ili poverljive Garmin PDF-ove.

---

## PRETHODNO POTVRĐEN HANDOFF (v1.1.8 — istorija i tehnički kontekst)

# GARMINAI PUBLIC — KANONSKI DOSIJE ZA NASTAVAK RADA
**Stanje: 16. novembar 2026. | Poslednja potvrđena aplikaciona verzija: 1.1.8 | Status: sintetički end-to-end recovery PASS**

> **PROČITAJ OVAJ ODELJAK PRVI U NOVOM RAZGOVORU.** Ovaj fajl je najnoviji, usaglašeni operativni status. Stariji `PROJECT_CONTINUITY_SR.md` dodaci sadrže istorijske napomene poput „v1.1.8 nije instaliran“, koje su sada **zastarele**. Razdvoji ono što je korisnik potvrdio u stvarnom okruženju od lokalnih testova i onoga što tek treba uraditi.

## 1. POTVRĐEN POSLEDNJI KORAK — v1.1.8 RECOVERY (16.11.2026)

Korisnik je potvrdio da je:
- Nadogradio Cloudflare Worker na recovery funkcionalnost v1.1.8 u **postojećoj** D1 bazi pomoću `Install-Recovery-V118.ps1`; izlaz: `PASS: Existing synthetic Cloudflare Worker upgraded to v1.1.8.`
- Izvorna instalaciona skripta imala PowerShell parser grešku `"$Stage: ..."` i zamenjena je **v1.1.8.1 PowerShell Parser Hotfix** (samo lokalni instalacioni hotfix). **Ne vraćati staru skriptu.**
- Na Renderu privremeno omogućio `GARMINAI_EDGE_RECOVERY_STAGING_ENABLED=1`, a prethodne testne prekidače držao na `0`.
- Zatražio i dobio preko povezanog, autentifikovanog **GarminAI MCP** četiri stvarno izvršena sintetička scenarija redom:

| Scenario | Rezultat koji je stvarno vratio MCP | Prateća read-only provera |
|---|---|---|
| `SIMULATE_RENDER_DELAY` | `SIMULATED_RENDER_DELAY_D1_PENDING`; `neon_write_attempted:false`, `d1_acknowledged:false`, `retry_safe:true` | `PENDING_SYNTHETIC`, `d1_claim_attempts:0` |
| `SIMULATE_NEON_UNAVAILABLE` | `SIMULATED_NEON_UNAVAILABLE_D1_PENDING`; `neon_write_attempted:false`, `d1_acknowledged:false`, `retry_safe:true` | `PENDING_SYNTHETIC`, `d1_claim_attempts:1` |
| `SIMULATE_D1_ACK_UNAVAILABLE` | `SIMULATED_D1_ACK_UNAVAILABLE_NEON_COMMITTED`; `neon_committed_or_existing:true`, `d1_acknowledged:false`, `retry_safe:true` | `PENDING_SYNTHETIC`, `d1_claim_attempts:2` |
| `RECOVER` | **`status:PASS`**; `neon_committed_or_existing:true`, `neon_duplicate_prevented:true`, `d1_acknowledged:true`, `d1_claim_attempts:3`, `subject_scoped:true` | **`ACKED_SYNTHETIC`**, `d1_acknowledged:true`, 3 pokušaja |

Potvrda za svaki MCP scenario: `confirmation="RUN_SYNTHETIC_DELIVERY_RECOVERY"`. Rezultat poslednjeg statusnog poziva bio je `neon_independently_queried:false`: dakle statusni alat ne predstavlja zasebnu SQL verifikaciju Neona; oslanjamo se na autentifikovani MCP rezultat. Scenariji su **simulacije preskočenih koraka** — nisu izazvani stvarni prekidi Rendera ili Neona. Nema automatskih pokušaja u pozadini; obrada se pokreće MCP pozivom.

**Poslednja korisnička potvrda:** `GARMINAI_EDGE_RECOVERY_STAGING_ENABLED=0` je vraćen nakon testiranja. Nije izvršena nova nezavisna provera vrednosti posle tog poteza; po potrebi proveriti kroz Render dijagnostiku. Ostali testni prekidači takođe treba da ostanu 0.

## 2. STATUS SISTEMA / ARHITEKTURA

- **GitHub**: `zbedic-tron/garminai`, projektni kod u `public/`; korisnik kopira sadržaj diferencijalnog ZIP-a na postojeće putanje GitHub web interfejsom.
- **Render Free**: `https://garminai-public-demo.onrender.com` — Python MCP server, `/healthz`, `/garmin/ingress/readiness`, `/garmin/ingress/delivery-recovery`. Pokretanje tipično `uvicorn garminai_public.http_server:app --host 0.0.0.0 --port $PORT --no-access-log`. Poslednje potvrđena aplikaciona verzija v1.1.8; pre novih izmena proveriti `/healthz` jer implementacija može biti ažurirana u međuvremenu.
- **ChatGPT privatni plugin**: `GarminAI MCP` → `https://garminai-public-demo.onrender.com/mcp-oauth-staging`; autentifikacija Neon OAuth + PKCE/CIMD. **10 alata** zaključno s v1.1.8. Promene liste: Settings → Manage app → Refresh tools.
- **Neon PostgreSQL**: schema `garminai`, role `garminai_app`, RLS i FORCE RLS, subject-scoped pristup; SQL migracije 001–005 ranije izvršene. Ne ponavljati bez razloga i ne dodeljivati UPDATE/DELETE prava aplikaciji samo zbog sintetičkog testa.
- **Cloudflare Workers Free + D1**: `https://garminai-synthetic-edge-v116.zbedic.workers.dev`, baza `garminai-synthetic-edge-v116`, Worker nadograđen v1.1.8. Izolovana sintetička šema za v1.1.6 / bridge v1.1.7 / recovery v1.1.8; D1 ACK posle potvrđenog Neon upisa. **Cloudflare nije podešen kao Garmin destinacija**.
- **Garmin OAuth**: Garmin Developer aplikacija sa Starter Activity API, povezivanje naloga ranije nezavisno potvrđeno preko MCP `get_garmin_connection_status`: `linked:true`, `status:STAGING_ONLY`, `activities_access:false`, `ai_sharing:false`. `/healthz` poruka `garmin_oauth:NOT_CONNECTED` odnosi se na DEMO kontekst i ne poništava ovu nezavisnu proveru.

### Uspešne istorijske etape
- v1.1.1: Neon inbox tabela + RLS/FORCE RLS, `GARMINAI_DB_CHECK: PASS` potvrđen.
- v1.1.2 → v1.1.3: `STORAGE_NOT_READY` otklonjen uklanjanjem nedozvoljenog `FOR UPDATE` iz aplikacione uloge bez UPDATE prava; sintetički Neon test zatim PASS.
- v1.1.4: fail-closed dijagnostika live Garmin ingress-a; readiness `BLOCKED`.
- v1.1.5: sintetički edge prototip, bez deploymenta.
- v1.1.6 / lokalni hotfixi 1.1.6.1–1.1.6.4: Cloudflare Workers Free + D1 objavljeni; stvarni sintetički test **200/200/409** i trajni D1 upis PASS; hotfixi su rešavali PowerShell/HTTP test skriptu.
- v1.1.7: autentifikovani MCP sintetički D1 → Neon → D1 ACK, zaštita od duplikata i izolacija PASS. Zaseban HMAC pseudonim, bez Garmin ID u D1.
- **v1.1.8: četiri recovery scenarija PASS, završni read-only `ACKED_SYNTHETIC`.**

### Tajne i konfiguracija (NE NAVODITI VREDNOSTI)
- Render: `GARMINAI_EDGE_BRIDGE_URL`, `GARMINAI_EDGE_BRIDGE_TOKEN`, `GARMINAI_EDGE_BRIDGE_STAGING_ENABLED=0`, `GARMINAI_EDGE_RECOVERY_STAGING_ENABLED=0`, `GARMINAI_PUSH_REHEARSAL_STAGING_ENABLED=0`.
- Cloudflare: `BRIDGE_TOKEN` i `LAB_TOKEN`, postavljeni kao tajne, bez upisa u GitHub; postojeća konfiguracija i D1 baza moraju se očuvati. Ne rotirati tajne bez razloga.
- Ne objavljivati: OAuth code/state, Client ID/Secret kad su osetljivi, JWT, DATABASE_URL, API ključeve, encryption key, lične Garmin podatke ili poverljive Garmin PDF dokumente.

## 3. TVRDA BEZBEDNOSNA I BUDŽETSKA PRAVILA

1. **0 € dodatnih troškova**. Besplatni postojeći planovi; nikakva plaćena pretplata/Enterprise/upgrade bez eksplicitnog dogovora. Proveravati kvote i naplatu pre novih resursa.
2. **Diferencijalni ZIP <100 fajlova**, idealno mnogo manje (GitHub browser upload ograničenje). Ne nuditi ponovno celog repoa. Svaki ZIP mora očuvati postojeće `public/` putanje.
3. **Nema stvarnog Garmin push prijema**, Garmin Endpoint Configuration ostaje isključena; javni ingress fail-closed (`503`), `/garmin/ingress/readiness` ostaje `BLOCKED`.
4. **Nema Garmin aktivnosti u AI** i nema stvarnih/izvedenih Garmin podataka u ChatGPT-u ili Cloudflare-u bez zasebne provere prava, privatnosti i ugovornog odobrenja. Developer License Agreement Rev H posebno reguliše AI, obradu kod trećih strana i poverljivost. Nije dovoljno samo korisničko OAuth odobrenje.
5. Garmin Starter Activity API je **PUSH_ONLY** bez istorijskog backfill-a. Dostupni Garmin IP opsezi u poverljivom dokumentu ne dokazuju sender authentication iza proxy-ja; ne verovati slepo `X-Forwarded-For`. Render Free uspavljivanje može trajati duže od Garminovog 30-sekundnog push timeout-a. Laboratorijski `BRIDGE_TOKEN` nije potpis Garmin zahteva.
6. Stvarni korisnički ID i aktivnosti ne smeju se pojaviti u laboratorijskim porukama; ograničena, fikciona, identitetski pseudonimizovana testna šema.
7. Bezbedna fail-closed semantika i idempotentni ponovni pokušaji; nema tvrdnje o produkcionoj spremnosti bez realnih dokaza.
8. Ne menjati zasebnu Windows GarminAI arhivu/aplikaciju bez korisnikovog zahteva. Ne objavljivati GitHub repo ili plugin javno bez odobrenja.

## 4. SLEDEĆI RAD — PLANIRAN v1.1.9, NIJE JOŠ IZVRŠEN

**Cilj**: Synthetic Delivery Reliability / Observability, bez promena produkcionog Garmin prijema.
- Dizajnirati istoriju isporuke, broj pokušaja, poslednju grešku sa sanitizovanim kodom, poslednji ACK; status samo autentifikovanog korisnika, bez ID/payload/leak-a.
- Proveriti bezbedan retry workflow za sintetičke događaje i način nadzora kada nema interaktivnog MCP poziva. Ne obećavati background retry dok ne postoji stvarni scheduler/implementacija. Razmotriti Cloudflare Free kvote i uslove pre bilo kakvog automatizovanog pokretanja.
- Planirati D1 retention/cleanup i limiter/test izolaciju, kao i fault-injection testove koji pokrivaju eventualno ponovno pokretanje radnika.
- Produkcioni live Garmin sender authentication, autorizacija trećeg provajdera za podatke, AI pravila i 30s SLA su i dalje **nezavisni, otvoreni blokatori**. Privatni live beta datum nije garantovan.
- Pre kodiranja: proveriti `/healthz` i postojeću strukturu repoa, čitati najnoviji dosije, rekonstruisati poslednji dif ZIP, ne ponavljati već uspešne migracije i testove bez razloga.

## 5. LOKALNE PUTANJE KOJE KORISNIK KORISTI

- Windows PowerShell: `D:\Downloads\GarminAI-Public-v1.1.6\public\edge_lab_v116` (postojeći `wrangler.toml` za D1 — ne pregaziti).
- Novi Cloudflare sintetički kod je u GitHub projektu `public/edge_lab_v116/`.
- Poslednji poznati ZIP: `GarminAI-Public-v1.1.8-Synthetic-Delivery-Recovery-Delta.zip`.
- Lokalni parser hotfix za deploy: `GarminAI-Public-v1.1.8.1-PowerShell-Parser-Hotfix.zip`.
- Ovaj dokument preporučeno držati kao **aktuelni kanonski** `public/docs/PROJECT_CONTINUITY_SR.md` u projektu, ali starije istorijske dodatke čuvati odvojeno; kada se verzija menja, zameniti kanonski status, ne dodavati nove kontradiktorne „trenutne“ naslove.

## 6. JEDNA PORUKA ZA POČETAK NOVOG RAZGOVORA

> Nastavljamo razvoj **GarminAI Public** prema priloženom KANONSKOM DOSIJEU. Trenutno potvrđen v1.1.8: četiri sintetička recovery scenarija preko GarminAI MCP-a uspešno prošla, završni D1 status `ACKED_SYNTHETIC`; testni flag vraćen na 0. Prvo proveri zdravlje postojeće aplikacije i poslednji status, pa nastavi sa planiranjem **v1.1.9 Synthetic Delivery Reliability/Observability**. Zadrži 0 € dodatnih troškova, diferencijalni ZIP <100 fajlova i sve bezbednosne zaštite. Ne otvaraj stvarni Garmin push ili AI pristup aktivnostima, ne ponavljaj migracije ili OAuth povezivanje. Vodi razvoj kroz instalabilne ZIP-ove i Windows PowerShell korake.

**Ovaj fajl ne sadrži pristupne tajne.** U novom threadu ga priloži, umesto oslanjanja samo na Memory. Novi thread treba da verifikuje trenutno stanje, jer dokument sadrži poslednje *potvrđeno* stanje, a ne automatski live nadzor.
