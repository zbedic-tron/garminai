# GarminAI Public v1.1.14 — START HERE (DESIGN-ONLY)

Datum: 28.11.2026.

## SVRHA PAKETA

Ovo je **isključivo dokumentacioni, diferencijalni ZIP** za sledeću etapu `Garmin Sender Trust Evidence Contract`.
**NIJE v1.1.14 implementacija, nije deploy paket i ne podiže verziju aplikacije.**
Nije menjana aplikaciona logika, MCP alat, Cloudflare Worker, Neon baza niti Render konfiguracija.

Razlog: u ovom razgovoru dostupni su kanonski dosije v1.1.13 i potvrđeni MCP rezultati, ali **ne i trenutno izvorno stablo privatnog GitHub repozitorijuma**. Bez uvida u kod ne treba izmišljati integraciju, menjati javne rute ili menjati Python module naslepo.

## TRENUTNO POTVRĐENO

- Render `GET /healthz`: `version=1.1.13`, `status=ok`, `mode=DEMO_ONLY`.
- Render `GET /garmin/ingress/sender-trust`: `version=1.1.13`, `GARMIN_SENDER_TRUST_EVIDENCE_READ_ONLY`, `production_readiness=BLOCKED`, `sender_authentication_verified=false`.
- Nakon Refresh tools novi 17. MCP `get_garmin_sender_trust_audit` pozvan je preko autentifikovane veze: `status=REVIEW_REQUIRED`, `attention=OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED`, `subject_scoped=true`.
- `garmin_push_enabled=false`, `real_garmin_activities_used=false`, `ai_data_sharing_enabled=false`, `automatic_retry_enabled=false`; sintetički operator flagovi isključeni.
- `garmin_oauth=NOT_CONNECTED` na javnom DEMO health endpointu **nije** pouzdana tvrdnja o privatnom stanju korisnikovog OAuth naloga.

## SADRŽAJ DELTA ZIP-A (4 fajla)

1. `V1114_START_HERE_SR.md` — ovo uputstvo.
2. `public/docs/V1114_SENDER_TRUST_EVIDENCE_PLAN_SR.md` — bezbednosni zahtevi, trust boundaries, dokazni uslovi i budući API ugovor.
3. `public/docs/V1114_SENDER_TRUST_TEST_MATRIX_SR.md` — scenario matrica sa kriterijumima prihvatanja.
4. `public/docs/PROJECT_CONTINUITY_SR.md` — ažurirani dosije sa poslednjim potvrđenim cloud statusom.

## ŠTA DALJE

1. Obezbediti čitanje aktuelnog `zbedic-tron/garminai` izvornog koda preko GitHub konekcije, ili dostaviti ZIP trenutnog izvora (bez secrets, `.env`, `wrangler.toml`, tokena i privatnih Garmin dokumenata).
2. Na osnovu izvora dizajnirati **minimalni** kodni v1.1.14 dodatak: read-only, bez live inbound POST rute, bez lažnih sender-verification tvrdnji.
3. Proveriti pravila iz relevantne, zvanične Garmin partnerske specifikacije u privatnom portalu. Ne prenositi NDA ili poverljive materijale u javni GitHub niti u odgovor; dovoljno je beležiti proverene kodove statusa i zaključke koji se smeju deliti.
4. Izvršiti lokalne Python/MCP testove i postojeće Node testove, sastaviti zaseban **kodni** delta ZIP sa manje od 100 fajlova. Tek taj naknadni paket može na GitHub/Render posle potvrde.

## NE RADITI

- **Ne deployovati ovaj paket kao verziju 1.1.14.** Dokumentaciju možeš arhivirati, ali nema razloga da se Render redeploy pokreće zbog ovog plana.
- Ne menjati Garmin Endpoint Configuration, Garmin push, Cloudflare Worker, D1/Neon, OAuth, secrets ni Render environment.
- Ne aktivirati live webhook, automatizovane retry-je, AI deljenje ili stvarne Garmin aktivnosti.
- Ne koristiti `X-Forwarded-For`, proizvoljna zaglavlja, IP/CIDR podudaranje ili povezani korisnički OAuth kao jedini dokaz identiteta Garmin pošiljaoca.
- Ne kupovati resurse: **0 € dodatnih troškova**.

## JAVNE REFERENCE (NE ZAMENJUJU PARTNERSKU SPECIFIKACIJU)

- https://developer.garmin.com/gc-developer-program/overview/ — Starter push-only.
- https://developer.garmin.com/gc-developer-program/enterprise/program-faq/ — tehnički detalji unutar Garmin Developer Portala.

Sve ostalo je status `NOT_ESTABLISHED` dok ne bude zvanično i dozvoljeno potvrđeno.
