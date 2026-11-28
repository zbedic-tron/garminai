# v1.1.14 — Acceptance / Adversarial Test Matrix

Status: **PLAN**, ne izvršeni testovi. Nema stvarnih Garmin aktivnosti. Sve datoteke/payloadi za buduće testove moraju biti izmišljeni.

| ID | Scenario | Očekivani ishod | Dokaz |
|---|---|---|---|
| T01 | Nema zvanične Garmin sender specifikacije | `REVIEW_REQUIRED`, `BLOCKED` | Negativni unit test |
| T02 | Postoji javna stranica o push-only, bez mehanizma provere | `NOT_ESTABLISHED`, `BLOCKED` | Unit test |
| T03 | Proizvoljni `X-Forwarded-For` tvrdi Garmin IP | Odbiti kao dokaz identiteta | Unit test |
| T04 | Proizvoljni `CF-Connecting-IP` preko origin bypass-a | Odbiti kao dokaz identiteta | Unit/integration simulacija |
| T05 | Klijent šalje `garmin-client-id` po izboru | Odbiti kao samostalan dokaz identiteta | Unit test |
| T06 | Poznat IP/CIDR ali bez potvrđenog sender auth protokola | `NOT_VERIFIED` | Unit test |
| T07 | OAuth nalog povezan, a identitet webhook pošiljaoca nije proveren | `BLOCKED` | Unit test |
| T08 | Sintetički `BRIDGE_TOKEN` odgovara | `SYNTHETIC_ONLY`, bez promene sender statusa | Unit test |
| T09 | D1 → Neon → ACK sintetički tok je `PASS` | Live spremnost i dalje `BLOCKED` | Regression test |
| T10 | Nema pouzdane evidence provenance, ali UI traži `VERIFIED` | Ne dozvoliti eskalaciju statusa | Unit test |
| T11 | Dokumentovano postoji partner mehanizam, ali nije implementiran | `DOCUMENTED_NOT_VERIFIED`, `BLOCKED` | Unit test |
| T12 | Dokumentovan mehanizam testiran samo lažnim ključem | `SYNTHETIC_TEST_ONLY`, ne live `VERIFIED` | Unit test |
| T13 | Nepoznata ili neispravna konfiguracija/kontradiktorni dokazi | Fail-closed `REVIEW_REQUIRED`, bez side effect-a | Unit test |
| T14 | Javni GET za status | Nema user/partner tajni, IP opsega ni privatnih dokaza | HTTP integration test |
| T15 | Privatni MCP poziv bez principal-a | Odbiti ili vratiti bezbedan auth failure | MCP integration test |
| T16 | Privatni MCP validnog principal-a | Samo dozvoljeni statusi, read-only | MCP integration test |
| T17 | Pokušaj aktivacije live push-a iz evidence servisa | Nema write/live prelaza | Unit/integration test |
| T18 | Stvarni Garmin payload ili token slučajno umetnut u test fixture | Test fixture odbijen/bez kopiranja u log | Review + test sanitizacije |
| T19 | Ne postoji dokazana durable ACK isporuka ispod partnerovog roka | Deadline `NOT_VALIDATED` | Unit test |
| T20 | Aktivnosti/AI consent status nije validiran | Nema AI deljenja; live `BLOCKED` | Unit test |
| T21 | Prekoračena dozvoljena konfiguracija ili neželjen automatski retry | Stanje se odbija, nema schedule-a | Integration test |
| T22 | Svi dokumentacioni i sintetički testovi PASS, partner dokaz i dalje nedostaje | `BLOCKED` | End-to-end read-only test |

## Kriterijumi izlaska iz v1.1.14

- Postoji **stvarni kodni** diff prema pročitanom izvornom repozitorijumu.
- Sve nove provere i regression suite uspešno prolaze, uz objavljen broj testova iz stvarnog izvršavanja.
- Autentifikovan v1.1.14 MCP read-only test potvrđuje očekivane statuse tek **nakon** Render deploya.
- `/healthz` eksplicitno prikazuje novu verziju samo ako je server zaista deployovan.
- `production_readiness=BLOCKED`, `garmin_push_enabled=false`, `real_garmin_activities_used=false`, `ai_data_sharing_enabled=false` ostaju istiniti dok se zvanično ne promene odobrenja i dokazi.
- Nema novih migracija, troškova, tajni, live webhook saobraćaja niti nedokumentovanih promena u postojećim Cloudflare/Neon resursima.

Testovi navedeni u tabeli su **zahtevi**, ne tvrdnja o rezultatu.
