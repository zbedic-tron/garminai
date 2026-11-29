# GarminAI Public — kontinuitet / checkpoint v1.1.20

**Datum:** 29.11.2026.  
**Status:** `LOCAL_VALIDATED_WAITING_MANUAL_GITHUB_DEPLOY_CI_MCP`.

**Radni postupak:** korisnik je zabranio asistentu automatski GitHub pristup; ni pretraga niti čitanje GitHub naloga nije dozvoljeno bez novog izričitog zahteva. Asistent priprema samo diff ZIP <100 fajlova; korisnik uploaduje sadržaj na GitHub, ručno radi commit, gleda Render `/healthz`, novu GET dijagnostiku, prethodne dijagnostike i Refresh tools. Trošak **0 EUR**.

**Istorija:** v1.1.14 evidence contract (6 gates) → v1.1.15 synthetic ACK lab → v1.1.16 spoofing threat model → v1.1.17 production route lock (7 503 handlers + ASGI) → v1.1.18 static release gate + startup invariant (22. MCP, HTTP + MCP potvrđeno) → v1.1.19 offline evidence readiness (23. MCP, HTTP potvrđeno, *MCP i CI nisu potvrđeni u ovoj sesiji*) → **v1.1.20 cross-layer safety audit** (24. MCP, još nije cloud potvrđen).

**v1.1.20:** ukršta 3 sloja bezbednosti: (1) v1.1.17 runtime metadata ruta i middleware-a, (2) v1.1.18 lokalni source AST gate, (3) v1.1.19 fiksni pending-evidence manifest. Read-only GET `/garmin/ingress/cross-layer-audit` i MCP `get_garmin_cross_layer_safety_audit`. Očekivano `CROSS_LAYER_CONSISTENT`, `error_codes=[]`, `checked_layers=3`, sva tri `layer_checks=true`; nikada ne odobrava produkciju.

**Verifikovano do sada:** byte-za-byte validiran rekonstruisani v1.1.19 paket; lokalno 459 Python PASS + 421 podtest u okviru istih Python testova, 48 Edge PASS, 63 browser PASS. **7 Python integracionih testova blokira nedostajući `mcp` paket** u ovom okruženju; GitHub CI obavezno proveriti posle uploada. Cloud Render i 24. MCP nisu još potvrđeni. Nije obavljeno čitanje GitHub repozitorijuma.

**Šest dokaznih kapija, sve PENDING (0/6):**
1. `GARMIN_PUSH_PARTNER_AUTH_MECHANISM_DOCUMENTED`
2. `TRUSTED_EDGE_CLIENT_ORIGIN_VALIDATED`
3. `GARMIN_SENDER_AUTHENTICATED_END_TO_END`
4. `DURABLE_LIVE_ACK_DEADLINE_TESTED`
5. `GARMIN_USER_OWNERSHIP_AND_CONSENT_BOUND`
6. `GARMIN_CONTRACT_AI_SHARING_REVIEW_COMPLETED`

**Nepregovarive zabrane:** produkcioni Garmin push `BLOCKED`, stvarne Garmin aktivnosti OFF, AI data sharing OFF, automatic retry OFF, nema upisa u Neon/D1, Cloudflare radnji, Garmin Endpoint Configuration, novih env flagova, tajni ili nepristupačne partnerske dokumentacije bez posebnog odobrenja. `STATIC_GATE_PASS`, `POLICY_PREFLIGHT_PASS` i `CROSS_LAYER_CONSISTENT` su interne offline kontrole, **nisu** dokaz autentifikacije stvarnog Garmin pošiljaoca. Sledeći uslov `OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED`.

**Nastavak u drugom razgovoru:** priložiti `V1120_MANIFEST.json` + ovaj `V1120_CONTINUITY_SR.md` ili ZIP. Korisnik poslati `/healthz`, `/garmin/ingress/cross-layer-audit`, GitHub Actions status i rezultat MCP `get_garmin_cross_layer_safety_audit` nakon Refresh tools. Ako novo MCP ime nije dostupno u trenutnoj sesiji, otvoriti nov razgovor; ne menjati produkciju automatski.
