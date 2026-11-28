# GarminAI Public v1.1.17 — Production Push Lockdown Guard

**Kodni diff na preglednoj grani; cloud/MCP poslednje potvrđeno v1.1.16.**

Nova ASGI middleware blokada sprečava poziv bilo kog `/garmin/push/*` handlera za mutirajuće HTTP metode, čak i kada bi greškom bio dodat drugi handler. Novi javni read-only GET `/garmin/ingress/production-lock` i 21. MCP `get_garmin_production_lockdown` prikazuju ograničeni in-process route snapshot.

Završiti pun Python/Edge/OAuth CI i proveriti Render `/healthz` v1.1.17, GET route `LOCKED_ROUTE_SNAPSHOT`, zatim Refresh tools i MCP read-only rezultat.

**Ovo nije Garmin sender-auth mehanizam niti odobrenje za produkciju.** `production_readiness=BLOCKED`, evidence 0/6, live Garmin push off, 0 EUR troškova.
