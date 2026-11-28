# v1.1.10 — Read-only synthetic D1/Neon integrity audit

## Svrha

v1.1.9 je read-only MCP-om potvrdio samo Cloudflare D1 `ACKED_SYNTHETIC` (3 claim pokušaja). v1.1.10 dodaje **zaseban Neon SELECT** kako bi se izbegla pogrešna tvrdnja da D1 ACK samostalno dokazuje postojanje sadržajno odgovarajućeg Neon reda.

## Dizajn

- `garmin_delivery_integrity_v1110.py`: `get_synthetic_delivery_integrity` se poziva isključivo iz privatnog, OAuth-proverenog MCP konteksta. Iz HMAC-a verificiranog subject-a i postojećeg bridge tokena izračunava **samo fiksni sintetički** v1.1.8 event ID. Ne prihvata activity ID kao argument korisnika.
- D1 se čita preko postojećeg `inspect` — ne poziva `seed`, `claim`, `ack`.
- Neon: novi `psycopg` connection sa `garminai_app` TLS URL-om; `SET TRANSACTION READ ONLY`; provera DB uloge i `ENABLE/FORCE RLS` na tri ključne tabele; `set_config('garminai.subject', ..., true)` unutar transakcije; provera veza u `athletes`/`garmin_credentials`; parametarski **SELECT jednog reda** `garmin_push_inbox WHERE subject=? AND activity_id=?`; poređenje SHA256 i normalizovanog minimalnog fictional sažetka. Ne koristi `FOR UPDATE`.
- Zasebna javna GET `/garmin/ingress/delivery-integrity` prikazuje samo static/config flagove. Ne koristi Neon ni D1 i ne sadrži status korisnika.

## Mapa rezultata

| D1 | Neon audit | Status | Značenje |
|---|---|---|---|
| `ACKED_SYNTHETIC` | `MATCHED` | `VERIFIED_ACKED` | Usaglašen sintetički red |
| `ACKED_SYNTHETIC` | `MISSING` | `ACKED_NEON_MISSING` | Ručno proveriti, ne pokušavati auto-retry |
| `ACKED_SYNTHETIC` | `MISMATCH` | `ACKED_NEON_MISMATCH` | Kontrolni sažetak ili sadržaj se ne poklapaju |
| `PENDING_SYNTHETIC` | `MATCHED` | `NEON_COMMITTED_ACK_PENDING` | Upis postoji, ACK nedostaje |
| `PENDING_SYNTHETIC` | `MISSING` | `PENDING_WITHOUT_NEON` | Za sada nema Neon upisa |
| `NOT_STARTED` | `MISSING` | `NOT_STARTED` | Nema sintetičkog događaja |
| Nedostupno / nepotvrđeno | bilo koje | `INDETERMINATE` | Nije nezavisno dokazano, ne izmišljati nalaz |

Po potrebi: `LINK_NOT_VERIFIED` kada povezivanje nije potvrđeno u Neonu; `AUDIT_UNAVAILABLE` za nedostupnu bazu, pogrešnu ulogu ili RLS. Ni tada se ne tvrdi da Neon red nedostaje.

## Čega nema

Nema pristupa stvarnom Garmin Activity API-ju, nema pregleda proizvoljnih/tuđih redova, nema slanja sadržaja ChatGPT-u, tajnih tokena, mutacija baze, novih D1 endpointa, background schedule-a ili produkcionih garancija. Prethodni D1 nema per-attempt error history, staleness i latencije; ne pokušavamo da ih rekonstruišemo bez dokaza.

Detaljna kontrolna lista za instalaciju: `V1110_START_HERE_SR.md` u korenu ZIP-a.
