# GarminAI Public v1.1.14 — Sender Evidence Contract

Datum: 28.11.2026. Status: **kodni delta pripremljen, nije deployovan**.
Poslednje **cloud potvrđeno**: v1.1.13 Render + 17. MCP `get_garmin_sender_trust_audit` read-only (`REVIEW_REQUIRED`, `OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED`).

## Šta donosi v1.1.14

- Novi bezbedni modul `garmin_sender_evidence_v1114.py` sa šest postojećih dokaznih kapija i eksplicitnim statusima `PENDING`, `NOT_ESTABLISHED`, `NOT_VERIFIED` i `BLOCKED`.
- Nova javna konfiguraciona ruta **GET `/garmin/ingress/sender-evidence`** bez korisničkih podataka i bez POST-a.
- Novi **18. privatni MCP alat** `get_garmin_sender_evidence_contract`, samo uz verifikovani principal i bez promene baze.
- `healthz` i indeks prikazuju 1.1.14 **tek kada se zaista izvrši deployment**.
- 23 nova offline testa. Dva postojeća istorijska testa se usklađuju sa novom HTTP verzijom; v1.1.13 servis i njegova semantika ostaju nepromenjeni.
- Nema novih PostgreSQL/D1 migracija, Cloudflare Worker deploya, env promenljivih, secret-a, retry-ja, AI deljenja ili stvarnog Garmin webhook-a.

## Kako pripremiti GitHub upload (Windows PowerShell)

**Ovaj početni ZIP je source delta + bezbedni builder, nije još direktan upload ZIP.** Builder iz aktuelnog GitHub `main` čita tačno četiri ranije proverena fajla, potvrđuje njihove Git blob SHA vrednosti, dodaje nove izmene, pa pravi konačan ZIP sa **10 fajlova**. Ne upisuje ništa na GitHub i ne dodiruje Render, Neon, Cloudflare ili Garmin.

1. Raspakuj ovaj ZIP u posebnu fasciklu (npr. `D:\Downloads\GarminAI-v1.1.14-Delta`).
2. U toj fascikli otvori Windows PowerShell i izvrši: `powershell -ExecutionPolicy Bypass -File .\Build-V1114-Delta.ps1`.
3. Ako dobiješ `PASS`, dobićeš `GarminAI-Public-v1.1.14-Upload-Ready-Delta.zip` i fasciklu `ready-v1114` sa istim sadržajem. To su pune datoteke za GitHub web upload, pod postojećim putanjama `public/...`.
4. Ako bilo koji SHA ili očekivani deo koda ne odgovara, builder staje **pre bilo kakvog pisanja**. Ne forsirati izmene; prvo proveriti nove verzije. Ako lokalni PowerShell ne može da kontaktira GitHub API, pošalji grešku — ne prepisuj ručno.
5. **Pre GitHub commita** pokrenuti testove nad kompletnim repozitorijumom u Python okruženju sa instaliranim zavisnostima: iz `public` pokrenuti `python -m unittest discover -s tests -p 'test_*.py'` i postojeće Node testove. U ovom razgovoru puni projektni regresioni testovi nisu mogli biti pokrenuti jer lokalno ne postoji kompletno runtime okruženje.
6. Tek nakon testova upload iz `ready-v1114`: menjani `public/garminai_public/http_server.py`, `public/garminai_public/mcp_oauth_demo.py`, dva istorijska test fajla, novi modul, novi test, dokumentaciju i korenski `V1114_START_HERE_SR.md`. Commit aktivira postojeći Render autoDeploy. Bez drugih promena.
7. Na Renderu proveriti `GET /healthz` = 1.1.14 i `GET /garmin/ingress/sender-evidence` = `BLOCKED`, `OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED`. Onda ChatGPT GarminAI MCP `Refresh tools` (18 alata) i pozvati **samo** `get_garmin_sender_evidence_contract` read-only.

## Zašto bez pravog Garmin sender verifikatora

Zvanična, važeća partnerska specifikacija autentifikacije Garmin Activity API push pošiljaoca još nije bezbedno verifikovana. To se ne može zameniti IP adresom, proxy zaglavljem, korisničkim OAuth-om ili sintetičkim `LAB_TOKEN`/`BRIDGE_TOKEN`. Formalni ugovor o dokazima ostaje `PENDING` čak i posle lokalnog PASS-a.

## Stalna ograničenja

**0 € dodatnih troškova**. Nema Garmin Endpoint Configuration, live POST prijema, stvarnih aktivnosti, AI deljenja, automatizovanog retry-ja, Cloudflare/Neon promena, secret-a u ZIP-u ili objavljivanja poverljive Garmin dokumentacije. Produkcioni status ostaje `BLOCKED`.
