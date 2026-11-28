# v1.1.14 — Garmin Sender Trust Evidence Contract (inženjerski plan)

Status: **DRAFT / DOCUMENTATION ONLY** — NIJE implementirano, nije pokrenut v1.1.14 MCP, nije bilo novog deploya.
Datum: 28.11.2026.

## A. Osnovni princip

Konfiguracija endpointa, korisnikov Garmin OAuth, IP adresa, `garmin-client-id` ili reverse-proxy header sami po sebi nisu dokaz da određeni HTTP POST potiče od ovlašćenog Garmin servisa. Autentifikacioni mehanizam treba da se zasniva na **zvaničnom Garmin partnerskom ugovoru/specifikaciji**, a ne pretpostavci da Garmin koristi HMAC, mTLS, Basic auth, custom header ili IP allowlist.

Zatvoreni (fail-closed) režim ostaje pravilo: `production_readiness=BLOCKED`, `private_live_beta_authorized=false`, `garmin_push_enabled=false`.

## B. Šest postojećih dokaznih kapija

| Kapija | Minimalna očekivana evidencija | Sadašnji rezultat |
|---|---|---|
| `GARMIN_PUSH_PARTNER_AUTH_MECHANISM_DOCUMENTED` | Zvanična, relevantna i važeća metoda autentifikacije baš za Connect Developer Activity API push; dokumentovati lokalnu referencu i reviziju, ne samu poverljivu specifikaciju | PENDING |
| `TRUSTED_EDGE_CLIENT_ORIGIN_VALIDATED` | Dokumentovan lanac klijent → dozvoljeni edge → aplikacija; direktan bypass onemogućen; headeri se ne prihvataju od proizvoljnog klijenta | PENDING |
| `GARMIN_SENDER_AUTHENTICATED_END_TO_END` | Pozitivni i negativni testovi stvarno specificiranog mehanizma, test replay-a ako se zahteva; nema samoprijavljenog identiteta | PENDING |
| `DURABLE_LIVE_ACK_DEADLINE_TESTED` | Trajno potvrđen prijem **pre** HTTP ACK, test hladnog starta i vremenskog ograničenja u dozvoljenoj integracionoj okolini | PENDING |
| `GARMIN_USER_OWNERSHIP_AND_CONSENT_BOUND` | Validiran identitet povezanog Garmin korisnika, aktivan pristanak, povlačenje saglasnosti i odgovarajuća obrada prava | PENDING |
| `GARMIN_CONTRACT_AI_SHARING_REVIEW_COMPLETED` | Uslovi licence, privacy i AI/treća strana pregledani i odobreni za konkretan slučaj upotrebe | PENDING |

Nijedna potvrđena sintetička isporuka ne zatvara ove kapije automatski.

## C. Trust boundary i threat model

- **Spoljni HTTP klijent** kontroliše telo, URL, većinu zaglavlja i može lažirati uobičajene proxy nagoveštaje (`X-Forwarded-For`, `Forwarded`, `X-Real-IP`, `garmin-client-id`, `CF-Connecting-IP` kada se endpoint može zaobići). Kao dokaz ne prihvatati header koji nije pouzdano postavio/verifikovao kontrolisani edge.
- **Pouzdani edge** može da dokaže šta je on zaista primio, ako je potvrđena ruta i sprečen origin bypass. Ipak, samo mrežno poreklo **nije dovoljno** da se tvrdi identitet Garmin pošiljaoca bez metode koju Garmin priznaje.
- **OAuth identitet korisnika** potvrđuje drugačiji odnos (korisnik/aplikacija), ne identitet servera koji šalje webhook.
- **Sintetički laboratorijski tokeni** (`LAB_TOKEN`, `BRIDGE_TOKEN`) nisu Garmin autentifikacija i nikada ne predstavljaju dokaz produkcione provenijencije.
- **D1/Neon laboratorijski ACK** potvrđuje samo testni, fikcioni događaj, ne Garminov stvarni rok ni end-to-end live isporuku.

## D. Predlog read-only contract-a nakon pregleda izvornog koda

Planirani izlaz buduće **privatne** dijagnostike sme da sadrži samo proverljive, bezbedne, redigovane statuse:

```json
{
  "version": "1.1.14",
  "mode": "SENDER_TRUST_EVIDENCE_CONTRACT_READ_ONLY",
  "read_only": true,
  "official_partner_sender_mechanism": "NOT_ESTABLISHED",
  "trusted_edge_origin": "NOT_VERIFIED",
  "sender_provenance": "NOT_VERIFIED",
  "live_ack_deadline": "NOT_VALIDATED",
  "garmin_user_consent_binding": "NOT_VALIDATED",
  "ai_third_party_contract_review": "PENDING",
  "production_readiness": "BLOCKED",
  "private_live_beta_authorized": false,
  "garmin_push_enabled": false,
  "real_garmin_activities_used": false,
  "ai_data_sharing_enabled": false,
  "automatic_retry_enabled": false
}
```

Ovo je **primer ugovora**, ne tvrdnja da nova MCP ruta ili alat postoje, niti da je potrebno dodati novi alat ako već postojeći v1.1.13 može bezbedno da se proširi. Ne unositi korisničke identifikatore, događaje, JWT, OAuth state, tajne, privatne IP opsege ili NDA tekst.

## E. Predložena postupnost implementacije

1. Pregledati `public/garminai_public`, ASGI/MCP registraciju i postojeće testove u privatnom repozitorijumu; tek tada odrediti **tačne** fajlove za menjanje.
2. Ugraditi stabilnu fail-closed shemu evidencije koja može da beleži `UNKNOWN`, `REVIEW_REQUIRED`, `DOCUMENTED_NOT_VERIFIED` i kasnije **samo na osnovu dozvoljene zvanične verifikacije** `VERIFIED`; ne dozvoliti `VERIFIED` na osnovu javnog GET-a ili lab simulacije.
3. Odvojiti status *dokumentovano* od *nezavisno testirano*, a posebno od *autorizovano za live*.
4. Ostati read-only bez novih POST ruta, scheduler-a, migracija, Cloudflare deploymenta, env promena i troškova.
5. Pokriti negativne putanje iz test matrice i ponoviti postojeće regression testove.
6. Na kraju, kodni delta ZIP <100 fajlova, test izveštaj, ažurirani continuity dosije. Deployment tek nakon zasebne provere i odobrenja.

## F. Zatvorena pitanja za ovlašćeni Garmin Developer Portal/support

- Kojim **konkretnim** mehanizmom se autentifikuju dolazne Connect Developer Activity API push poruke za Starter Access? Postoji li verifikabilan potpis, zajednički secret, mTLS, posebno zaglavlje ili samo podržani mrežni izvor? Dokumentovati samo potvrđenu opciju.
- Koji su zvanični postupci provere i rotacije, key rollover, replay zaštite, preusmeravanja, proxy terminacije i promene opsega izvora?
- Da li Garmin garantuje vreme odgovora/ACK semantiku i ponavljanje pri timeout-u ili HTTP grešci? Za koji tip push-a? Testirati realne granice **tek kada je zvanično i ugovorno dozvoljeno**.
- Kako se user ID/permission/deregistration binduje uz stvarnog korisnika i šta se zahteva pri opozivu pristanka?
- Koje su granice za treće strane i AI procesiranje, uključujući hosting/pohranu/transfere podataka?

**Poverljiva dokumenta/ključevi:** ne kopirati u repozitorijum ili chat. Ažurirati samo dokazni status i reviziju koju je dozvoljeno javno pominjati.

## G. Otvoreni produkcioni blokatori

Prema potvrđenom v1.1.13 MCP rezultatu:

- `TRUSTED_GARMIN_SENDER_PROVENANCE_UNVERIFIED`
- `RENDER_FREE_COLD_START_DEADLINE_NOT_GUARANTEED`
- `PUBLIC_WEBHOOK_DURABLE_ACK_PATH_NOT_VALIDATED`
- `GARMIN_TERMS_AI_AND_THIRD_PARTY_SHARING_REVIEW_PENDING`

Nijedan blokator se ne uklanja dokumentacionim radom. Nema lažnog `PASS`.
