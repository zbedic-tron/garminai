# GarminAI Public v1.1.20 — Cross-Layer Safety Audit

## Svrha

Read-only fail-closed dijagnostika ukršta **tri već postojeća** lokalna izvora:

1. **v1.1.17** `lockdown_snapshot`: da li je ASGI `GarminPushLockdown` instaliran i da li je svih sedam Garmin push ruta i dalje blokirano na nivou deklaracije.
2. **v1.1.18** `public_release_gate_report`: statička AST provera kodnih putanja, guard-a, 503 handlera i MCP registracije; izvore čita samo sa lokalno deployovanog checkout-a.
3. **v1.1.19** `public_evidence_readiness_report`: fiksni offline manifest sa šest dokaza PENDING, bez unosa dokumenata i bez dozvole za live prijem.

`inspect_cross_layer_snapshots(candidate)` je čista funkcija za offline sintetičke fixture-e. Poredi **stroge tipove** (npr. `"false"` nije `false`), tačna polja, očekivane verzije modula, broj ruta, identitet i redosled svih šest kapija, `read_only`, `BLOCKED` i zabrane live funkcija.

Pozitivan rezultat: `CROSS_LAYER_CONSISTENT` sa `error_codes=[]`, `layer_checks` sva tri `true`, `0/6`, `BLOCKED`.
Negativan rezultat: `CROSS_LAYER_DRIFT_REVIEW_REQUIRED` sa **samo šiframa odstupanja**, uvek `0/6`, `BLOCKED`, bez odavanja napadačkih ili poverljivih ulaznih vrednosti. Izveštaj nije dozvola za produkciju.

## Pristup

- **Javno samo GET:** `/garmin/ingress/cross-layer-audit`, bez pregledanja request-a, zaglavlja, query/body sadržaja; `cache-control: no-store`, `nosniff`. Nije ulaz za Garmin webhook.
- **Privatni 24. MCP:** `get_garmin_cross_layer_safety_audit`, zahteva već verifikovani MCP `VerifiedPrincipal`; anoniman pokušaj vraća `AUTH_REQUIRED` bez detalja snapshot-a.
- Ni jedan endpoint ne prihvata dokumente, navodne podpise, IP, potvrde kapija ili promenljive koje mogu da uključe Garmin prijem.

## Granice dokaza

**Nije** proverena zvanična Garmin partner-specifikacija, Garmin sender auth, trusted edge izvori, live ACK rok, real webhook HTTP tok, Cloudflare/Neon podaci, stvarni treninzi ili ugovorno pravo AI deljenja. Sve kapije ostaju **0/6**, `production_readiness=BLOCKED` i `next=OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED`.

Audit proverava *doslednost interna tri izveštaja*, ne može nezavisno da dokaže njihovu istinitost, a posebno ne može da se koristi kao opravdanje za aktiviranje Garmin Endpoint Configuration.

## Operativna pravila

GitHub commit isključivo ručno korisnik. Bez dodatnih troškova. ZIP samo novi/izmenjeni fajlovi i ispod 100. Nema stvarnog Garmin push-a, AI sharing, auto retry, Neon/D1/Cloudflare migracija, novih environment promenljivih ni pristupa korisničkim aktivnostima. Nastaviti sa fiksnom offline evidencijom i zvaničnom spec dokumentacijom, samo ako korisnik zasebno odobri eventualni novi integracioni korak.
