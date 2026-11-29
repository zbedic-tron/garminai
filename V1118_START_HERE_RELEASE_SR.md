# GarminAI Public v1.1.18 — GitHub upload-ready delta (ručno)

**Ovo je rezultat offline buildera, namenjen ručnom uploadu.** U trenutku izrade paketa poslednja stvarno potvrđena cloud/MCP verzija je v1.1.17. CI i novi MCP za 1.1.18 su još nepotvrđeni.

## Upload na GitHub (ručno)

1. Raspakuj `GarminAI-Public-v1.1.18-GitHub-Upload-Ready-Delta.zip` u praznu fasciklu.
2. U svom repozitorijumu `zbedic-tron/garminai` (po mogućstvu u novoj grani) kopiraj / uploaduj **sve fajlove iz raspakovane fascikle**, zadržavajući relativne putanje. Ne uploaduj sam ZIP kao jedan fajl. Dodatni fajlovi su ispod ograničenja od 100 po jednom uploadu.
3. Commit pokreće ažurirani GitHub Actions CI i na `main` i u PR-u. Očekujemo kompletan Python/Edge/OAuth/browser PASS. Ako CI padne, ne smatramo verziju ispravnom; analiziramo logove bez zaobilaženja zaštita.
4. Proveri `https://garminai-public-demo.onrender.com/healthz` (`version: 1.1.18`) i `https://garminai-public-demo.onrender.com/garmin/ingress/release-gate` (`STATIC_GATE_PASS`, `production_readiness: BLOCKED`).
5. GarminAI MCP → Refresh tools. Očekuje se 22 alata. Pozvati `get_garmin_release_security_gate` isključivo read-only i proveriti `subject_scoped=true`, `authenticated_mcp=true` i `STATIC_GATE_PASS`.

## Granice i pravila

Ovo nije zvanična Garmin sender autentifikacija niti odobrenje za real push. Sedam Garmin push POST ruta ostaje blokirano sa HTTP 503, svih šest produkcionih dokaznih kapija je PENDING. Nema novih migracija, Cloudflare deploya, stvarnih Garmin aktivnosti, AI deljenja, automatskog retry-ja ili novih troškova (0 EUR).

**Bitno:** Paket je napravljen iz lokalnog ZIP-a repozitorijuma koji si ti ručno preuzeo. Nije bilo ChatGPT pristupa GitHub-u ni automatskog upisa u repozitorijum.
