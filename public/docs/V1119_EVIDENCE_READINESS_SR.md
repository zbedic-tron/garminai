# GarminAI Public v1.1.19 — Official Sender Evidence Readiness (offline preflight)

**Status ovog dokumenta:** implementacija pripremljena; cloud deployment / MCP v1.1.19 **još nisu potvrđeni**. Poslednja potvrđena cloud/MCP provera, po korisnikovom izveštaju iz zasebnog razgovora, jeste **v1.1.18** (`STATIC_GATE_PASS`, `0/6`, produkcija `BLOCKED`).

## Cilj

Statički proveriti da postojeća lista od šest dokaznih kapija nije izmenjena, dopunjena ili lažno proglašena potvrđenom. Ova revizija **ne prihvata, ne učitava i ne skladišti** partner-specifikacije, dokumente, PDF-ove, tajne, IP adrese, tokene ili stvarne Garmin podatke.

Novi `garmin_sender_evidence_readiness_v1119.py` preuzima **izvornu** listu iz `garmin_sender_trust_v1113.EVIDENCE_GATES` i odgovarajuće tipove dokaza iz `garmin_sender_evidence_v1114.GATE_EVIDENCE`. Novi `inspect_evidence_manifest` radi **isključivo kao čista funkcija nad sintetičkim fixture podacima u CI-ju**. Insistira na šest tačno uređenih kapija, predviđenoj vrsti dokaza, `verification=PENDING`, `artifact_metadata=None` i odsustvu nepoznatih polja. Bilo koji pokušaj prijavljivanja `VERIFIED`, `APPROVED`, dokumenta, URL-a ili dodatnog tajnog polja vraća samo bezbedne kodove grešaka.

**Važno:** `POLICY_PREFLIGHT_PASS` znači samo da je **prazan procesni obrazac** dosledan postojećim pravilima. To **nije** potvrda ijedne dokazne kapije, prihvatanje dokumenata ili dokaz autentifikacije Garmin pošiljaoca.

## Šest kanonskih kapija (svaka ostaje PENDING)

| # | Identifikator | Potrebna vrsta dokaza (postojeći ugovor v1.1.14) |
|---|---|---|
| 1 | `GARMIN_PUSH_PARTNER_AUTH_MECHANISM_DOCUMENTED` | `OFFICIAL_PARTNER_SPEC_REVIEW` |
| 2 | `TRUSTED_EDGE_CLIENT_ORIGIN_VALIDATED` | `TRUST_BOUNDARY_AND_ORIGIN_TEST` |
| 3 | `GARMIN_SENDER_AUTHENTICATED_END_TO_END` | `OFFICIAL_MECHANISM_NEGATIVE_AND_POSITIVE_TESTS` |
| 4 | `DURABLE_LIVE_ACK_DEADLINE_TESTED` | `AUTHORIZED_LIVE_DEADLINE_AND_COMMIT_TEST` |
| 5 | `GARMIN_USER_OWNERSHIP_AND_CONSENT_BOUND` | `VERIFIED_OWNER_AND_CONSENT_REVIEW` |
| 6 | `GARMIN_CONTRACT_AI_SHARING_REVIEW_COMPLETED` | `PARTNER_CONTRACT_AND_AI_PRIVACY_REVIEW` |

`review_track` nazivi u rezultatu su **naš interni plan revizije, ne tvrdnja o zvaničnim Garmin smernicama**. Ovaj korak ne podrazumeva da Garmin pruža HMAC potpis, IP allowlist ili određeni ACK SLA; uslove sme da utvrdi samo zvanična partner-specifikacija i odgovarajuća nezavisna validacija.

## Public HTTP i authenticated MCP

- Novo **GET-only** `/garmin/ingress/evidence-readiness` vraća `version=1.1.19`, `status=REVIEW_REQUIRED`, `preflight_status=POLICY_PREFLIGHT_PASS` kada je obrazac neoštećen, svih šest postojećih zahteva sa `verification=PENDING`, `evidence_gates_verified=0`, `production_readiness=BLOCKED` i `next=OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED`. Bez ličnih podataka i bez prihvatanja unosa u URL-u ili zaglavljima.
- Novi **23. MCP alat** `get_garmin_sender_evidence_readiness` zahteva postojeći verifikovani `VerifiedPrincipal` i dodaje `authenticated_mcp=true`, `subject_scoped=true`. Neautentifikovan poziv dobija `AUTH_REQUIRED`, bez liste zahteva ili podataka o subjektu.
- Postojeći HTTP `/garmin/ingress/release-gate` ostaje v1.1.18 provera statičke politike; njen sopstveni `version=1.1.18` predstavlja verziju **modula provere**, dok `/healthz` v1.1.19 označava **verziju deployovane aplikacije**.
- **Bez** novih POST ruta, novih env varijabli, ulaznih dokumenata, DB pristupa, Cloudflare/Neon migracija, Render podešavanja, stvarnog Garmin push-a, AI deljenja ili automatskog retry-ja.

## Ručna potvrda nakon uploada

1. Raspakovati diferencijalni ZIP i uploadovati **sadržaj sa tačnim putanjama** na GitHub; ne uploadovati ZIP kao jedan fajl. Korisnik sam radi commit. Ne koristi se GitHub konektor.
2. Proveriti GitHub Actions `GarminAI v1.1.19 offline regression`; ako CI padne, ne smatrati verziju potvrđenom.
3. Na Renderu `/healthz` treba da pokaže `1.1.19`; `/garmin/ingress/release-gate` i dalje `STATIC_GATE_PASS`; novi `/garmin/ingress/evidence-readiness` treba da vrati `POLICY_PREFLIGHT_PASS`, `0/6`, `BLOCKED`.
4. GarminAI MCP **Refresh tools** i poziv `get_garmin_sender_evidence_readiness`: 23 alata, `authenticated_mcp=true`, `subject_scoped=true`, `0/6`, `BLOCKED`. Ako novi alat nije vidljiv u staroj sesiji, proveriti iz novog razgovora; to nije razlog za automatsko menjanje infrastrukture.

**Nepregovarivo:** 0 EUR dodatnih troškova, produkcioni prijem `BLOCKED`, stvarni Garmin push isključen, 0/6, bez novih troškova, secret-a ili stvarnih podataka. Pre produkcione autorizacije pribaviti stvarnu zvaničnu partnersku specifikaciju i izvršiti posebno odobrene bezbednosne provere.
