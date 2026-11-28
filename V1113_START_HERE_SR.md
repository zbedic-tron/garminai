# START HERE — GarminAI Public v1.1.13

**VERZIJA v1.1.13 JE PRIPREMLJENA I LOKALNO TESTIRANA; JOŠ NIJE DEPLOYOVANA.**

Najnovije potvrđeno korisničko stanje: **v1.1.12 `SYNTHETIC_BASELINE_VERIFIED`**, pozvano kroz autentifikovani GarminAI MCP, testni prekidači isključeni, `production_readiness=BLOCKED`.

## Šta instalirati

- Preneti fajlove iz `public/` u iste GitHub `public/` putanje. Ne dirati Cloudflare niti Neon. Ne dodavati env varijable.
- `/healthz` očekivano v1.1.13; `/garmin/ingress/sender-trust` treba da ostane `BLOCKED`.
- `Refresh tools`, ukupno **17 MCP alata**; pokrenuti **samo read-only** `get_garmin_sender_trust_audit`.
- Ne koristiti Garmin Endpoint Configuration, ne pokretati stvarne Garmin aktivnosti, ne pokretati real push.

## Šta je implementirano

- Formalna lista šest dokaza neophodnih pre Garmin live prijema; ništa se ne proglašava verifikovanim bez dokaza.
- Javni read-only pregled bez privatnih podataka i privatni MCP pregled za verifikovani subjekt.
- Negativni offline testovi za falsifikovana zaglavlja i sam CIDR match. Stvarni Garmin auth mehanizam **nije poznat ni implementiran**.

## Testovi

- Python `324 PASS` + `152 subtests PASS`.
- Cloudflare Node `59 PASS`.
- OAuth/browser Node `63 PASS`.
- Lokalno kompletno MCP podizanje nije potvrđeno (nema `mcp` biblioteke u lokalnoj testnoj slici). Cloud testovi v1.1.13 nisu izvršeni.

Za detalje: `public/docs/V1113_SENDER_TRUST_AUDIT_SR.md`, `public/docs/PROJECT_CONTINUITY_SR.md`.
