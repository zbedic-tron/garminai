# START HERE — GarminAI Public v1.1.12

**SYNTHETIC OPERATIONAL READINESS / READ-ONLY.** Pripremljeno 28.11.2026.

## Instalacija — samo GitHub + Render

1. Raspakovati ovaj mali delta ZIP; promene iz `public/` spojiti sa postojećim GitHub projektom `zbedic-tron/garminai`, zadržavajući iste poddirektorijume i imena fajlova. Nema kompletne zamene repozitorijuma, a korisnik ne mora ručno da menja Python kod.
2. Commit u GitHub. Render Free očekivano automatski redeployuje projekat.
3. `https://garminai-public-demo.onrender.com/healthz` treba da vrati `version=1.1.12`.
4. `https://garminai-public-demo.onrender.com/garmin/ingress/operational-readiness` treba da vrati `mode=SYNTHETIC_OPERATIONAL_CONFIG_READ_ONLY`, `production_readiness=BLOCKED`, `operator_synthetic_test_flags_disabled=true` (ako su prekidači zaista ugašeni).
5. ChatGPT → GarminAI MCP → Refresh tools → ukupno **16 alata**. Pozovi samo **read-only** `get_synthetic_operational_readiness` i pošalji rezultat.

**NE POKRETATI**: nijednu Cloudflare instalacionu skriptu, D1/Neon SQL migracije, sintetičke retry/seed/claim scenarije, Garmin push ili stvarno preuzimanje aktivnosti. **NE MENJATI** tokene, `wrangler.toml`, URL-ove, OAuth povezivanje ili Render env varijable ako već imaju očekivane vrednosti.

## Očekivani rezultat (nepotvrđen dok se ne pozove live MCP)

```json
{
  "version":"1.1.12",
  "status":"OK",
  "operational_state":"SYNTHETIC_BASELINE_VERIFIED",
  "previous_recovery_fixture_integrity":"VERIFIED_ACKED",
  "previous_recovery_neon_independently_queried":true,
  "monitor_fixture_d1_delivery":"ACKED_SYNTHETIC",
  "monitor_neon_independently_queried":false,
  "production_readiness":"BLOCKED",
  "private_live_beta_authorized":false
}
```

**Nezavisna Neon provera odnosi se SAMO na v1.1.8 recovery fixture.** v1.1.11 monitor je drugi D1 događaj; njegove redove ovaj novi alat ne proverava samostalno u Neonu.

## Poslednja potvrđena etapa — v1.1.11

Korisnik je 28.11.2026. pokrenuo četiri `RUN_SYNTHETIC_MONITOR_V1111` scenarija: `SEED_PENDING`, `SIMULATE_NEON_UNAVAILABLE`, `SIMULATE_ACK_UNAVAILABLE`, `RECOVER`; svi prošli, završni `ACKED_SYNTHETIC`, 3 pokušaja, 1 preostao, bounded history sa fail/claim/ack, `attention=NONE`. Posle toga korisnik je osvežio Render i MCP; naš read-only monitor je ponovo vratio isto stanje. Operator flag korisnik je potvrdio vraćen na 0, ali privatna v1.1.12 konfiguraciona provera će ga tek sada samostalno proveriti.

## Za novi razgovor

Glavna dokumentacija: `public/docs/PROJECT_CONTINUITY_SR.md` i `public/docs/V1112_OPERATIONAL_READINESS_SR.md`. Ne preskakati bezbednosne blokatore zbog sintetičkog PASS-a. Nema novih troškova (0 EUR), diff <100 fajlova.
