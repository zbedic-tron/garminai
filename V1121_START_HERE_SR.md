# GarminAI Public v1.1.21 — RUČNI UPLOAD (29.11.2026.)

## Ukratko

**Nova verzija:** Offline Negative Canary Matrix (Fail-Closed Regression). Ovo je offline
samotestiranje tri postojeće zaštite: 36 namenski oštećenih *kopija* lokalnih
izveštaja mora biti odbijeno od v1.1.20 Cross-Layer audit-a. Nema stvarnog
Garmin push-a, mrežnih autentifikacionih provera, migracija, dokumenata ili upisa.
Prolaz **ne znači** dokazan Garmin sender authentication niti spremnost produkcije.

## Naš standardni postupak — bez GitHub konektora

1. Raspakuj **ceo** `GarminAI-Public-v1.1.21-GitHub-Upload-Ready-Delta.zip`.
2. Na svom GitHub-u, grana `main`, uploaduj **sadržaj ZIP-a** sa istim putanjama,
   menjajući postojeće fajlove gde se imena poklapaju. ZIP kao jedan fajl ne uploadovati.
   Paket sadrži manje od 100 fajlova; GitHub pristup ostaje isključivo kod korisnika.
3. Potvrdi da je GitHub Actions workflow *GarminAI v1.1.21 offline regression* zelen.
   Ako testovi ne prolaze, ne smatraj izdanje potvrđenim; pošalji mi grešku.
4. Na Renderu sačekaj `Live`; GET `/healthz` očekuje `version: 1.1.21`.
5. GET `/garmin/ingress/negative-canaries` očekuje:
   `status=CANARY_MATRIX_PASS`, `negative_canaries_rejected=36`,
   `negative_canaries_total=36`, `failed_case_ids=[]`,
   `baseline_consistent=true`, `production_readiness=BLOCKED`, `evidence_gates_verified=0`.
6. Postojeći GET `/garmin/ingress/cross-layer-audit` mora ostati
   `version=1.1.20`, `CROSS_LAYER_CONSISTENT`, `3/3` i `BLOCKED`.
7. U ChatGPT GarminAI MCP uradi **Refresh tools**; očekuje se ukupno **25 alata**,
   uključujući novi `get_garmin_negative_canary_matrix`. Ako nova sesija vidi
   alat, pozvati ga **samo read-only** i proveriti iste agregate.

**Ne menjati** Render env, Neon, D1, Cloudflare Worker, Garmin Endpoint Configuration,
Garmin API konekciju ili push autorizaciju. Budžet **0 EUR dodatnih troškova**.

## Ograničenja i CI

Lokalno: **471 Python PASS** (434 podtesta unutar Python skupa),
**48 Edge PASS**, **63 browser/OAuth PASS** (7+8+31+17).
**Sedam MCP-zavisnih integracionih testova nije lokalno izvršeno** jer u
lokalnom okruženju nije instalirana Python biblioteka `mcp`; svi ih moraju
proveriti GitHub Actions. Lokalna sintetička matrica: **36/36 odbijenih
namerno pokvarenih scenarija**. Testiranje stvarnog Garmin HTTP prijema NIJE rađeno.

## Rollback

Ako se Render ne podigne ili proveri vrate grešku, ne isključivati zaštite.
Vratiti prethodni poznat uspešan commit v1.1.20 koristeći standardni GitHub
history/revert, ponovo deployovati i prijaviti relevantne logove (bez tajni).

Dokumenti: `V1121_MANIFEST.json`, `V1121_CONTINUITY_SR.md`,
`public/docs/V1121_NEGATIVE_CANARY_MATRIX_SR.md`.
