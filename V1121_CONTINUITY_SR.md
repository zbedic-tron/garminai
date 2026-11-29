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
