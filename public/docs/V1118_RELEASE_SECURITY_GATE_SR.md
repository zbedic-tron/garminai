# GarminAI Public v1.1.18 — Release Security Gate

**Status:** kompletna offline integracija priprema se iz **ručno preuzetog** lokalnog ZIP-a repozitorijuma. v1.1.17 ostaje poslednja potvrđena cloud/MCP verzija sve dok se ne provere GitHub Actions, Render i MCP.

## Cilj

Nakon v1.1.17 aktivne ASGI blokade uvodimo **CI politiku izdavanja**: statički AST skener iz četiri izvora mora da potvrdi da su middleware i svih sedam Garmin push handlera ostali nepromenjeni. Fail-closed kontrola vraća samo kodove grešaka i ne vidi stvarni Garmin API, tokene ili korisničke aktivnosti.

## Šta se proverava

- `GarminPushLockdown` je prvi ASGI user middleware; nije uklonjen ili dupliran.
- Sedam `/garmin/push/*` ruta pojavljuju se tačno po jednom, bez novih push ruta/mountova; svaka je samo `POST` i koristi `garmin_push_disabled`.
- Handler `garmin_push_disabled` vraća HTTP 503 i `garmin_push_not_enabled`.
- Middleware zadržava četiri mutirajuća HTTP metoda (POST, PUT, PATCH, DELETE), segmentni prefix `/garmin/push` i case-insensitive proveru.
- Prethodni 21. MCP alat `get_garmin_production_lockdown` i dalje postoji; puni regresioni test sada očekuje novi 22. read-only alat `get_garmin_release_security_gate`.
- Promena statičkog koda ili nepoznata lista ruta automatski rezultira `STATIC_GATE_FAILED` i zaustavlja CI.

## Javni i privatni read-only interfejsi

- GET `/garmin/ingress/release-gate` računa statičku proveru **četiri lokalna izvora u tekućoj aplikaciji**, bez objavljivanja koda, tajni, IP adresa ili korisničkih podataka. Ako lokalna datoteka nedostaje, vraća `STATIC_GATE_FAILED`, bez autorizacije live push-a.
- Novi 22. autentifikovani MCP `get_garmin_release_security_gate` zahteva već verificirani principal i daje isti agregatni izveštaj uz `subject_scoped=true`.
- Podrazumevani `production_readiness` je **uvek** `BLOCKED` — čak i kada je `STATIC_GATE_PASS`. Ovaj PASS nije proverena Garmin autentifikacija ili proverena reverse-proxy putanja.

## Dodatna zaštita pri pokretanju (ASGI startup fail-closed)

`require_release_gate_pass()` se poziva na početku ASGI `lifespan` startup-a. Ako statička politika ne prođe (ili source fajl nedostaje), startup prekida pokretanje sa kodom `GARMIN_RELEASE_SECURITY_GATE_BLOCKED`. Ovo je potrebno zato što samo GitHub Actions greška ne mora sprečiti Render automatski deployment paralelan sa CI-jem. Rizik je prekid dostupnosti aplikacije na novom deployu umesto tihog otključavanja — usklađeno sa pravilom fail-closed. Provera i dalje nije dokaz stvarne Garmin sender autentifikacije.

## CI i manualni upload

Offline builder čita isključivo **ručno dostavljen lokalni ZIP aktuelnog repozitorijuma** i fail-closed proverava njegovu v1.1.17 strukturu. Generiše puni upload ZIP (manje od 100 fajlova), ne prepisuje originalni ZIP i **nikada ne kontaktira GitHub**. Ažurira postojeći GitHub Actions workflow da puni Python, Node/Edge i OAuth/browser testovi rade i na ručnom `push` commitu na `main` (ranije samo PR).

Na dostavljenom potpunom repozitorijumu lokalno je dobijeno 436 Python PASS, 7 DESELECTED (nedostaje MCP paket), 48 Edge PASS i 63 browser/OAuth PASS. Puni GitHub Actions još nije rađen za v1.1.18. Detalji su u V1118_REAL_SOURCE_VALIDATION_SR.md. Ne tvrditi da su Render i MCP potvrđeni dok ne postoji konkretan odgovor sa tih servisa.

## Granice

Ovaj korak nije produkcioni Garmin webhook niti oficijelni sender-auth test. Svih šest evidence kapija ostaje PENDING. Postojeći ASGI middleware i sedam Garmin POST ruta ne otključavaju se, nema novih migracija, Cloudflare deploya, auto retry-ja, AI deljenja, realnih Garmin aktivnosti ili dodatnog troška. **0 EUR.**
