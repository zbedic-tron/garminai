# GarminAI Public v1.1.10 — START HERE

**Izdanje:** 28.11.2026. | **Status:** lokalno testirano i upakovano; **NIJE** još objavljeno na korisnikovom Renderu/Cloudflare-u.

## Potvrđena polazna tačka

Korisnik je potvrdio v1.1.9 MCP `get_synthetic_delivery_observability`: `ACKED_SYNTHETIC`, `d1_acknowledged=true`, `d1_claim_attempts=3`, ručni i automatski retry isključeni, `production_readiness=BLOCKED`. Taj alat **nije** nezavisno pročitao Neon (`neon_independently_queried=false`). Ranija v1.1.8 četiri sintetička recovery scenarija su prošla.

## Šta je novo

- Novi **13. privatni MCP alat** `get_synthetic_delivery_integrity`, read-only D1 + nezavisni Neon RLS audit jednog **isključivo sintetičkog v1.1.8** zapisa.
- D1 ACK i `payload_sha256`/JSON u Neonu proveravaju se nezavisno; samo usaglašen zapis daje `VERIFIED_ACKED`. Nedostajanje, neusaglašenost, nedostupnost baze ili D1 rute imaju **različite** statuse.
- Nova javna **konfiguraciona** ruta `GET /garmin/ingress/delivery-integrity` ne čita korisničke podatke.
- Postojeći MCP alati za oporavak i ručni retry **nisu menjani**. Nema novih migracija, Cloudflare deploya, tokena, flagova, niti automatskih pozadinskih zadataka.

## Postavljanje na GitHub (kada korisnik odluči)

1. Preuzmi `GarminAI-Public-v1.1.10-Synthetic-Delivery-Integrity-Delta.zip`.
2. ZIP je **diferencijalni**: raspakuj i prekopiraj datoteke iz `public/` preko **istih putanja** postojećeg GitHub repozitorijuma `zbedic-tron/garminai`. NEMOJ zameniti ceo repo samo sadržajem delta ZIP-a.
3. Sačuvaj izmene (Commit) i proveri Render deploy. **Ne menjaj Render Environment**; `GARMINAI_EDGE_BRIDGE_URL`, `GARMINAI_EDGE_BRIDGE_TOKEN` i `DATABASE_URL` ostaju kakvi jesu. Svi operator test flags treba da ostanu `0`.
4. Proveri `https://garminai-public-demo.onrender.com/healthz` -> `version:1.1.10`. Proveri `https://garminai-public-demo.onrender.com/garmin/ingress/delivery-integrity` -> `version:1.1.10`, `production_readiness:BLOCKED`, `private_neon_audit_via_authenticated_mcp_only:true`.
5. U ChatGPT GarminAI MCP → **Refresh tools**, očekuje se **13 alata**.
6. Pozovi isključivo READ-ONLY `get_synthetic_delivery_integrity`. Uz prethodno potvrđeni v1.1.9 rezultat i očuvanu Neon bazu, očekuje se `status:VERIFIED_ACKED`, `neon_receipt_state:MATCHED`, `neon_independently_queried:true`, `d1_delivery_state:ACKED_SYNTHETIC`, `d1_claim_attempts:3`, `attention:NONE`. Ovo je **očekivanje**, ne još potvrđen rezultat.
7. Ako je rezultat drugi, **ne pokretati retry, ne menjati D1/Neon i ne otvarati Garmin push**. Pošalji isključivo redigovani MCP rezultat; razdvojićemo `ACKED_NEON_MISSING`, `ACKED_NEON_MISMATCH`, `INDETERMINATE` i `NOT_STARTED`. Nikada ne slati tajne.

**Nemoj:** ponavljati Cloudflare instalaciju, Neon migracije 001–005, povezivanje Garmin naloga, uvoditi cron/scheduler, menjati `wrangler.toml` ili podešavati Garmin Endpoint Configuration.

## Lokalna verifikacija pre isporuke

- `python -m pytest -q` → **286 passed, 104 subtests passed**.
- `node --test edge_lab_v115/test_worker.mjs edge_lab_v116/test_worker.mjs edge_lab_v116/test_bridge_v117.mjs edge_lab_v116/test_recovery_v118.mjs` → **50 passed**.
- Četiri Node OAuth/browser skripte → **17+7+8+31 = 63 passed**.
- `python -m compileall` prošao.
- Nismo pokretali stvarni Neon upit na korisnikovoj bazi niti objavili Render deployment. Puni ASGI/MCP startup nije pokrenut lokalno jer paket `mcp` nije instaliran u ovom okruženju. Sledeći stvarni korak je korisnikov kontrolisani deployment i read-only MCP poziv.

## Bezbednosna pravila

**0 EUR dodatnih troškova**; diferencijalni ZIP ima mnogo manje od 100 fajlova; bez stvarnih Garmin aktivnosti, stvarnog push-a, AI deljenja, novih korisničkih tajni ili proširenja SQL privilegija. Public push ostaje 503 i produkciona spremnost `BLOCKED`. Garmin licenca i autentifikacija stvarnog pošiljaoca ostaju otvoreni blokatori privatnog live testa.

Sledeći plan tek nakon potvrde v1.1.10: proučiti zahtev za redigovanom istorijom neuspelih isporuka i nadzorom zaostalih sintetičkih događaja. **Trenutna D1 šema nema istoriju grešaka ni vreme poslednjeg ACK-a**, pa je ne prikazujemo kao da postoji.
