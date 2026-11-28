# GarminAI Public v1.1.14 — Sender Trust Evidence Contract

**Stanje:** kodni delta pripremljen protiv aktuelnog GitHub `main` v1.1.13; **nije deployovan ni potvrđen preko v1.1.14 MCP-a**.

## Cilj i granice

Novi modul `garminai_public/garmin_sender_evidence_v1114.py` predstavlja read-only, fail-closed ugovor o potrebnim dokazima. Nadograđuje v1.1.13 audit, ali **ne verifikuje ni jednog Garmin pošiljaoca**, ne čita D1/Neon, ne menja Garmin API ili korisničke podatke i ne otvara POST. Nema promena u postojećim `/garmin/push/*` rutama: svih sedam nastavlja da vraća HTTP 503.

| Dokazna kapija | Potreban dokaz (kategorija) | Trenutno |
|---|---|---|
| `GARMIN_PUSH_PARTNER_AUTH_MECHANISM_DOCUMENTED` | `OFFICIAL_PARTNER_SPEC_REVIEW` | `PENDING` |
| `TRUSTED_EDGE_CLIENT_ORIGIN_VALIDATED` | `TRUST_BOUNDARY_AND_ORIGIN_TEST` | `PENDING` |
| `GARMIN_SENDER_AUTHENTICATED_END_TO_END` | `OFFICIAL_MECHANISM_NEGATIVE_AND_POSITIVE_TESTS` | `PENDING` |
| `DURABLE_LIVE_ACK_DEADLINE_TESTED` | `AUTHORIZED_LIVE_DEADLINE_AND_COMMIT_TEST` | `PENDING` |
| `GARMIN_USER_OWNERSHIP_AND_CONSENT_BOUND` | `VERIFIED_OWNER_AND_CONSENT_REVIEW` | `PENDING` |
| `GARMIN_CONTRACT_AI_SHARING_REVIEW_COMPLETED` | `PARTNER_CONTRACT_AND_AI_PRIVACY_REVIEW` | `PENDING` |

Verifikovana korisnička MCP sesija dokazuje samo ovlašćenje za čitanje privatnog dijagnostičkog statusa. **Nije dokaz** Garmin webhook server autentifikacije. `http_forwarded_headers`, socket IP/CIDR i bilo koji neprovereni `X-Garmin-Signature` ostaju nedovoljni.

## Read-only interfejsi

- Javni `GET /garmin/ingress/sender-evidence` daje bezbedan pregled kapija bez identifikatora, headera, URL-ova privatnih servisa ili poverljivih konfiguracija. Odgovori `cache-control: no-store` i `x-content-type-options: nosniff`.
- Privatni MCP `get_garmin_sender_evidence_contract` koristi postojeći Neon/OAuth verified principal. Zadržava status `REVIEW_REQUIRED`, ili `AUTH_REQUIRED` za neispravan principal u offline helperu, i `RESTORE_TEST_FLAGS_TO_ZERO` pri uključenim testnim prekidačima.
- Javni i privatni prikaz bezuslovno imaju `production_readiness=BLOCKED`, `garmin_push_enabled=false`, `real_garmin_activities_used=false`, `ai_data_sharing_enabled=false`, `automatic_retry_enabled=false`.
- Ne postoje nova podešavanja koja mogu da postave `verified=true`. Nema potrebe za novim tajnama ni konfiguracijom.

## Testovi

`public/tests/test_garmin_sender_evidence_v1114.py` sadrži **23** deterministička offline testa: identitet, šest kapija, odbijanje preuranjenog PASS-a, sprečavanje curenja vrednosti env, neautorizovani principal, proveru realne verifikovane testne identitetske klase, HTTP GET/405, lažna zaglavlja, svih sedam 503 POST ruta, i registraciju MCP/HTTP veze nakon patch-a. Testovi koriste samo fikcione podatke i RFC5737 TEST-NET adrese.

**Lokalna provera u ovom razgovoru nije kompletan MCP ASGI/regresioni test na stvarnom repo checkout-u.** Verzija 1.1.14 nije potvrđena na Renderu dok operator ne instalira i ne pozove stvarni MCP alat.

## Poznate prepreke produkciji

- `TRUSTED_GARMIN_SENDER_PROVENANCE_UNVERIFIED`
- `RENDER_FREE_COLD_START_DEADLINE_NOT_GUARANTEED`
- `PUBLIC_WEBHOOK_DURABLE_ACK_PATH_NOT_VALIDATED`
- `GARMIN_TERMS_AI_AND_THIRD_PARTY_SHARING_REVIEW_PENDING`

Ne pretpostavljati da Garmin koristi HMAC, mTLS, potpis ili statičan IP allowlist dok se odgovarajuća partnerska specifikacija ne proveri. Ne objavljivati NDA materijal, tajne ili IP opsege na GitHub-u.

**Budžet i sigurnost:** 0 € dodatnih troškova, diferencialni ZIP ispod 100 fajlova, bez live Garmin push-a i bez AI deljenja.
