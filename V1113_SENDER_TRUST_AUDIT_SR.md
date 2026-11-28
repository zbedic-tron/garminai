# GarminAI Public v1.1.13 — Sender Trust & Ingress Security Audit

**Stanje:** lokalno testirano, nije produkciono primenjeno niti potvrđeno stvarnim MCP pozivom. Datum pripreme: 28.11.2026.

## Cilj

Posle v1.1.12 `SYNTHETIC_BASELINE_VERIFIED` preći sa čisto sintetičkog toka na formalno definisanje *dokaza* potrebnih pre bilo kakvog stvarnog Garmin push prijema. **Nijedan stvarni webhook nije omogućen.** Ne tvrdimo da Garmin nudi HMAC potpis po zahtevu, mTLS, standardnu IP listu ili drugi konkretan metod dok to ne proverimo u važećoj partnerskoj dokumentaciji. Povezan korisnički OAuth **ne autentifikuje pošiljaoca webhooks-a**.

## Novo

- `garminai_public/garmin_sender_trust_v1113.py`: strogo read-only, javni konfiguracioni pregled `/garmin/ingress/sender-trust` i privatna MCP funkcija `get_garmin_sender_trust_audit` (17. alat). Javna ruta nikada ne čita D1, Neon, korisnički identitet, payload ni stvarne IP adrese.
- `offline_source_claim_probe` je negativni laboratorijski test. Može ustanoviti da IP utiče na pregled, ali **uvek** vraća `sender_authenticated=false`, `live_ingress_allowed=false`; ne sme se povezivati sa `/garmin/push/*` rutama.
- Jedanaest vrsta izvora lažnih dokaza, uključujući spoof `X-Forwarded-For`, `CF-Connecting-IP`, `True-Client-IP`, `Authorization`, proizvoljno zaglavlje nalik potpisu, pa čak i socket CIDR testni match, ne dobijaju autorizaciju. Koriste se samo RFC 5737 TEST-NET adrese u testovima, bez pravih Garmin CIDR opsega.
- **Nema novih SQL migracija, Cloudflare Worker deploya, Render env promenljivih, eksternih zahteva ili plaćenih servisa.**

## Trenutna matrica dokaza (sve PENDING)

| Zahtev pre live probe | Kako ga dokazati, a ne pretpostaviti |
|---|---|
| Garmin partner-auth mehanizam | Pročitati ažurne, *partnerske* push-specifikacije za ovaj Garmin nalog; utvrditi potpis/mTLS/allowlist i stvarni protokol; sačuvati samo interni zapis provere, bez kredencijala u javnom repou |
| Poreklo klijenta u pouzdanom Cloudflare ingress-u | Utvrditi tačno koja Cloudflare polja su pouzdana i gde se validiraju; bez poverenja u korisničke HTTP `X-Forwarded-For` vrednosti |
| End-to-end dokaz Garmin pošiljaoca | Implementirati proveru po **dokumentovanom** mehanizmu, uključujući replay zaštitu i bezbedno odbijanje, tek kada je specifikacija potvrđena |
| Trajni webhook ACK u dozvoljenom roku | Dokazati trajni D1 commit pre HTTP potvrde, idempotentnost, neprekidni prijem, oporavak i ograničenja besplatnog hostinga; sintetički test nije dovoljan |
| Povezivanje događaja sa ovlašćenim Garmin korisnikom | Dokazati vlasništvo i važeću korisničku dozvolu na osnovu legitimnog server-side mapiranja, a ne polja iz dolaznog JSON-a |
| Ugovorna obrada i AI deljenje | Završiti pregled važećeg Garminovog ugovora i mogućnosti dozvoljene upotrebe podataka; korisnička saglasnost sama nije dovoljna |

Zasebni poznati blokatori ostaju: `TRUSTED_GARMIN_SENDER_PROVENANCE_UNVERIFIED`, `RENDER_FREE_COLD_START_DEADLINE_NOT_GUARANTEED`, `PUBLIC_WEBHOOK_DURABLE_ACK_PATH_NOT_VALIDATED`, `GARMIN_TERMS_AI_AND_THIRD_PARTY_SHARING_REVIEW_PENDING`.

## Deployment samo za dijagnostiku

1. Prekopirati diferencijalni ZIP uz postojeće `public/` putanje i Commit na GitHub. Render treba da vrati `/healthz` verziju `1.1.13`.
2. Otvoriti `GET https://garminai-public-demo.onrender.com/garmin/ingress/sender-trust`. Očekivano: `production_readiness=BLOCKED`, `sender_authentication_verified=false`, `pending_evidence_gates` sa šest kodova i `private_live_beta_authorized=false`.
3. U GarminAI MCP uraditi **Refresh tools**, očekivati 17 alata. Pozvati samo **read-only** `get_garmin_sender_trust_audit`; očekivano `status=REVIEW_REQUIRED`, `attention=OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED` ako su testni prekidači ugašeni.
4. **Ne uključivati** nijedan testni flag, stvarni Garmin Endpoint Configuration, Garmin API preuzimanja ili AI deljenje. Sedam postojećih `/garmin/push/*` POST ruta nastavljaju da vraćaju HTTP 503.

## Provere i ograničenja

Lokalno: 324 Python testa i 152 podtesta, 59 Edge testova, 63 OAuth/browser simulacije. Testovi potvrđuju da spoofed header i source CIDR nisu dovoljni; nisu stvarni napadi protiv Garmin mreže. Nema pokrenutog kompletnog MCP ASGI servera lokalno (biblioteka `mcp` nije dostupna u ovom testnom okruženju), pa je Render/MCP izvršavanje **nepotvrđeno** do deploymenta. Nema nezavisnog live network sender testa, ni potvrde da Garmin šalje potpise.

## Javni referentni izvori (nisu zamena za partnerski ugovor)

- Garmin Starter Access Overview: https://developer.garmin.com/gc-developer-program/overview/ (push-only Activity API).
- Garmin Developer Portal: https://developerportal.garmin.com/developer-programs/connect-developer-api (punu tehničku dokumentaciju proveriti na autorizovanom portalu).
- Cloudflare HTTP headers: https://developers.cloudflare.com/fundamentals/reference/http-headers/ (identitet izvora zavisi od proxy konteksta).

**Politika:** 0 € dodatnih troškova, nema javnog potvrđivanja neproverenog izvora, nema Garmin real push ili AI deljenja, diferencijalni ZIP ispod 100 fajlova.
