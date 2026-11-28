# GarminAI Public v1.1.16 — Trusted Ingress Threat Model

**Status: kod na preglednoj grani, još nije deployovan.** Polazna cloud/MCP verzija v1.1.15.

## Svrha i granice

Proveriti negativne tvrdnje o poreklu zahteva na osnovu 24 fiksna izmišljena ASGI scenarija. Ni jedna probe ne identifikuje stvarni Garmin sistem. Ne pretpostavlja se HMAC, mTLS, signiranje ili IP allowlist bez zvanične partner specifikacije.

U testovima su samo dokumentacioni IP opsezi RFC5737 (`192.0.2.0/24`, `198.51.100.0/24`) i RFC3849 (`2001:db8::/32`). Njihovo podudaranje nije autentifikacija pošiljaoca.

## Testne klase

- Direktni peer i spoofing `X-Forwarded-For`, `CF-Connecting-IP`, `Forwarded`, `X-Real-IP`, `True-Client-IP`, uključujući mixed-case, multihop i CRLF vrednost
- Sintetički IPv4 i IPv6 CIDR match/miss, CIDR match uz proxy claim, nevažeći/nedostajući ASGI socket peer
- Lažni `x-garmin-signature`, `Authorization`, OAuth link, `x-edge-verified`, method override, replay-protection i origin-bypass header

Svaki rezultat mora biti `BLOCKED`, `sender_authenticated=false`, `production_ingress_authorized=false`. `LAB_PASS` znači samo da je test *odbijanja* uspešno izvršen, ne da je pozitivan dokaz Garmin autentifikacije.

## Read-only izlazi

- GET `/garmin/ingress/threat-model` prikazuje samo scenarije, reason-code i booleane; ne čita aktuelna HTTP zaglavlja, ne vraća IP adrese, tokene ni tajne. POST daje 405.
- 20. privatni MCP `get_synthetic_ingress_threat_model` zahteva već verifikovan OAuth principal; ne čita Neon i ne piše podatke.
- `/healthz` pokazuje v1.1.16 tek nakon stvarnog Render deploymenta.

## Bezbednost

Svih sedam `garmin/push/*` POST ruta i dalje daje 503. Svih šest v1.1.14 sender-evidence kapija ostaje PENDING. Nema produkcionog Garmin webhook autentifikatora, dodatnih migracija, Cloudflare deploya, secrets, realnih aktivnosti, auto retry-ja ili AI deljenja.

**Budžet: 0 EUR.** Sledeći blokator: `OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED`.
