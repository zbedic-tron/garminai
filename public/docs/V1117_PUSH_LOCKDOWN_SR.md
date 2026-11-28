# GarminAI Public v1.1.17 — Independent Production Push Lockdown Guard

**Status: KOD NA PREGLEDNOJ GRANI, nije cloud verifikovano.** Polazna potvrđena cloud/MCP verzija v1.1.16.

## Zašto ovo radimo

Ranije verzije su dobro proveravale sintetičke pretnje, ali nisu aktivno sprečavale da se budući handler slučajno poveže na javnu Garmin push rutu. Ova verzija dodaje odbranu u dubinu na ASGI sloju.

## Opseg blokade

- `GarminPushLockdown` pre Starlette rutiranja presreće `POST`, `PUT`, `PATCH`, `DELETE` za `/garmin/push` i `/garmin/push/*`, uključujući mešana velika i mala slova.
- Odgovor je HTTP 503 `garmin_push_not_enabled`, bez čitanja request body-ja, bez oslanjanja na IP/HTTP header/OAuth ili env.
- Postojećih sedam POST handlera `garmin_push_disabled` ostaje netaknuto; middleware samo dodaje nezavisni veto.
- Ne presreće `/garmin/oauth/authorize` niti `POST /mcp-oauth-staging` i zato ne kvari postojeći OAuth / MCP.
- Ograničenje: ova zaštita se odnosi na kanonske ASGI putanje i ovaj proces; nije zamena za verified reverse-proxy trust boundary niti dokaz o svim mogućim URL prepisivanjima pre ASGI.

## Snapshot i testovi

- GET `/garmin/ingress/production-lock` prikazuje bezbedne agregirane booleane, bez privatnih IP adresa, tokena ili događaja. `LOCKED_ROUTE_SNAPSHOT` zahteva middleware i svih sedam istih zaključanih ruta.
- Novi 21. privatni MCP `get_garmin_production_lockdown` zahteva postojeći verified OAuth principal; nema Neon/D1 čitanja ili upisa.
- 21 nova offline testa pokriva neovlašćeni dodatni handler, root prefix, četiri mutirajuća metoda, OAuth izuzetak, middleware drift, nepoznatu rutu, promenjenu rutu/metodu, falsifikovane env vrednosti, subject-scope i odsustvo tajni.
- Ako pregled ruta više ne odgovara očekivanoj postavci, status je `ROUTE_DRIFT_REVIEW_REQUIRED`. `production_readiness=BLOCKED` ostaje bezuslovan.

## Šta NIJE potvrđeno

Stvarna Garmin webhook autentifikacija; potpis ili mrežni identitet pošiljaoca; Cloudflare/Render provenance; stvarni 30-sekundni ACK; Garmin ugovorna dozvola za ChatGPT/AI. Novi guard ne zatvara nijednu od šest dokaznih kapija.

Nema novih migracija, Cloudflare deploya, stvarnih aktivnosti, AI deljenja, auto retry-ja, novih operaterskih parametara ili dodatnog troška. **0 EUR.**
