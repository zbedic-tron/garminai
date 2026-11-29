# GarminAI Public v1.1.18 — ručni GitHub upload (DELTA)

**STATUS: SPREMNO ZA PR / NIJE DEPLOYOVANO.** Poslednja cloud/MCP potvrda: **v1.1.17**. Paket je napravljen isključivo iz korisnički preuzetog `garminai-main.zip`; nije bilo pristupa GitHub nalogu, Renderu, Garminu, Neonu ili Cloudflare-u.

## Najbezbedniji postupak

1. Raspakuj ovaj ZIP u praznu fasciklu. Ne uploaduj ZIP kao jednu datoteku.
2. Na GitHub-u ručno kreiraj novu granu **`v1.1.18-release-gate`** polazeći od aktuelnog `main` (ne menjaj direktno `main`).
3. Na novu granu uploaduj **sve fajlove sa njihovim relativnim putanjama**, npr. `public/garminai_public/http_server.py` mora da zameni upravo taj fajl. Posebno proveri da su direktorijumi `.github/`, `public/garminai_public/`, `public/tests/` i `public/docs/` ostali tačni. Ako pregled promene pokazuje neplanirane duplikate ili dodatne direktorijume, prekini upload.
4. Otvori Pull Request ka `main` i proveri GitHub Actions **`GarminAI v1.1.18 offline regression`**. Očekuju se svi Python, Edge i OAuth/browser testovi, bez neuspeha. Ako provera padne, nemoj merge ili deployment.
5. Tek kada CI bude zelen, ručno spoji PR. Render potom proveri na `/healthz` (očekivano `1.1.18`) i `/garmin/ingress/release-gate` (očekivano `STATIC_GATE_PASS`, `production_readiness: BLOCKED`).
6. U GarminAI MCP uradi **Refresh tools**; očekuje se 22 alata, uključujući read-only `get_garmin_release_security_gate`. Provera mora vratiti `authenticated_mcp=true`, `subject_scoped=true` i `STATIC_GATE_PASS`.

## Stvarne lokalne provere ovog paketa

- Na stvarnom korisničkom ZIP-u builder je prošao: `STATIC_GATE_PASS`, generisao **23 fajla uključujući dodatni izveštaj**; izvorni builder bez izveštaja generisao je 22.
- Python: **436 PASS; 7 DESELECTED; 330 subtests PASS.** Sedam deselectovanih provera u `test_garmin_production_lock_v1117.py` zahtevaju paket `mcp` koji nije instaliran u lokalnom okruženju i nije moguće preuzeti ga zbog ograničenog mrežnog pristupa. Nisu proverene i ne smeju se računati kao PASS. Potpuni GitHub Actions CI mora proći sve.
- Edge Node: **48 PASS**.
- OAuth/browser simulacije: **63 PASS** (7 + 8 + 31 + 17).
- Python syntax compilation: PASS.
- Ovo nisu realne Garmin aktivnosti niti nezavisna produkciona sender autentifikacija.

## Stroge granice

Garmin produkcioni prijem **BLOCKED**, šest dokaznih kapija **0/6**, stvarni push **isključen**. Nema promena env varijabli, Render konfiguracije, Neon migracija, Cloudflare deploya, AI deljenja, automatskog retry-ja, stvarnih Garmin podataka ili dodatnih troškova (**0 EUR**). Novi ASGI startup gate može zaustaviti aplikaciju ako ne vidi očekivane zaštitne izvore. Zato prvo CI na PR grani.
