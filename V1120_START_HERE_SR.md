# GarminAI Public v1.1.20 — START HERE (RUČNI UPLOAD)

**Datum:** 29.11.2026.  
**Izdanje:** `Cross-Layer Safety Audit` (offline/read-only, bez stvarnog Garmin prijema).

## Priprema

- Ovaj ZIP je **diferencijalni paket**: sadrži pune sadržaje samo novih i izmenjenih fajlova u odnosu na rekonstruisani v1.1.19 kod koji je korisnik potvrdio Render HTTP snimcima.
- **Raspakuj ZIP**, zatim uploaduj **sadržaj**, ne ZIP kao jedan fajl. Sačuvaj relativne direktorijume i zameni postojeće fajlove. Ručno u GitHub repo `zbedic-tron/garminai`, bez bilo kakvog automatskog pristupa asistenta.
- Najbezbednije je da koristiš posebnu granu i GitHub Actions pre merge-a. Ako koristiš dosadašnji direktan upload u `main`, imaj na umu da Render može automatski da redeployuje pre zelenog CI-ja.
- GitHub Actions `GarminAI v1.1.20 offline regression` proveri posle commita. Lokalni testovi ispod nisu zamena za cloud CI.

## Render — nakon uspešnog deploya

1. `https://garminai-public-demo.onrender.com/healthz` → `"version":"1.1.20"`, `status=ok`.
2. `https://garminai-public-demo.onrender.com/garmin/ingress/cross-layer-audit` → `status=CROSS_LAYER_CONSISTENT`, `error_codes=[]`, `checked_layers=3`, sva tri `layer_checks=true`, `evidence_gates_verified=0`, `production_readiness=BLOCKED`.
3. `https://garminai-public-demo.onrender.com/garmin/ingress/evidence-readiness` → stari modul v1.1.19, `POLICY_PREFLIGHT_PASS`, 0/6, `BLOCKED`.
4. `https://garminai-public-demo.onrender.com/garmin/ingress/release-gate` → stari modul v1.1.18, `STATIC_GATE_PASS`, `BLOCKED`.
5. ChatGPT GarminAI MCP → **Refresh tools**, očekuje se **24** alata, novi read-only `get_garmin_cross_layer_safety_audit`. Pozovi ga (po potrebi u novom razgovoru); ne koristi stvarne Garmin aktivnosti niti write alate.

**Upozorenje:** `CROSS_LAYER_CONSISTENT` nije potvrda identiteta Garmin pošiljaoca, nije verifikacija partnerske specifikacije ni live ingress-a. Produkcija ostaje **BLOCKED**, šest dokaznih kapija **0/6**.

Ako Render nije `Live` ili kontrola prijavi drift, proveri CI/Render logove; **ne otključavaj Garmin push, ne menjaj env ili migracije**. Vraćanje na prethodni provereni commit je prihvatljiv način oporavka.

## Lokalna validacija

- Python: **459 passed**, **421 subtests passed**; **7 failed** u ovom okruženju isključivo zbog `ModuleNotFoundError: No module named 'mcp'` (isti poznati skup integracionih testova); potrebno potvrditi puni GitHub CI.
- Edge/Node: **48 PASS**.
- OAuth/browser: **63 PASS** (7 + 8 + 31 + 17).
- Sintetički incidentni slučajevi: 30 negativnih scenarija, samo simulacije; nikakav live Garmin test.
- `public_release_gate_report()` → `STATIC_GATE_PASS`; lokalni `inspect_cross_layer_snapshots()` → `CROSS_LAYER_CONSISTENT` sa unapred definisanim testnim ASGI snapshotom.

**Kontinuitet:** `V1120_MANIFEST.json` i `V1120_CONTINUITY_SR.md`. Bez automatskog GitHub pristupa. Trošak **0 €**.
