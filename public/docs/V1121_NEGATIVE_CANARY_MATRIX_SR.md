# GarminAI Public v1.1.21 — Offline Negative Canary Matrix

## Predmet kontrole

v1.1.20 upoređuje tri read-only izvora: v1.1.17 ASGI route lockdown,
v1.1.18 static release gate i v1.1.19 evidence readiness. v1.1.21 izvodi
**36 fiksnih, izmišljenih promena** nad duboko kopiranim izveštajima i proverava
da v1.1.20 detektor svaku odbija. Primeri: nepostojeći middleware, promenjen
push route count, lažno `VERIFIED`, promenjen redosled evidence review queue,
lažna autentifikacija Garmin pošiljaoca, aktiviran retry ili promenjen tip
`read_only` polja.

Kontrola poseduje **pozitivan uslov**: netaknut lokalni skup mora biti
`CROSS_LAYER_CONSISTENT`. Ako početni izveštaj ne prođe ili barem jedan negativni
scenarijo ostane neotkriven, izlaz je `CANARY_MATRIX_REVIEW_REQUIRED` sa
fiksnim kodovima greške i ID-jevima scenarija (bez sadržaja). Čak i kada je
`CANARY_MATRIX_PASS`, to samo potvrđuje sposobnost ovog detektora da prepozna
poznatu sintetičku regresiju; ne govori ništa o stvarnim Garmin webhookovima.

## Interfejs

- GET `/garmin/ingress/negative-canaries`: nema ulaznih parametara, ne čita
  zaglavlja ili telo, ne upisuje i ima `Cache-Control: no-store`.
- `get_garmin_negative_canary_matrix`: 25. MCP alat, autentifikovani subjekt,
  isključivo read-only; za neproverenog subjekta vraća samo `AUTH_REQUIRED`.
- Pri uspehu očekivano: `version=1.1.21`, `status=CANARY_MATRIX_PASS`,
  `negative_canaries_rejected=36`, `negative_canaries_total=36`,
  `failed_case_ids=[]`, `evidence_gates_verified=0`, `production_readiness=BLOCKED`.
- Pri neuspehu `CANARY_MATRIX_REVIEW_REQUIRED`; nema curenja ulaznih izveštaja,
  izuzetaka, tajni, Garmin podataka ili vlasničkih dokumenata.

## Negativne i pozitivne kontrole

- 36 fiksnih slučajeva i jedan pozitivan početni skup; bez mreže.
- Test koji simulira detektor što uvek vraća PASS mora da prijavi **36 neuspešnih
  kanarinca**, a ne da lažno prođe.
- Stroga provera tipova (`"false"` nije isto što i `False`; `1` nije `True`).
- Nema izmene pravih 7 POST/503 push ruta, statusa 0/6, consent, Neon/D1/Cloudflare
  ili datoteka sa realnim podacima.

## Granice tvrdnje

`CANARY_MATRIX_PASS` / `CROSS_LAYER_CONSISTENT` / `STATIC_GATE_PASS` su isključivo
lokalne, offline bezbednosne provere. **Nijedna ne autentifikuje stvarnog Garmin
pošiljaoca**, ne potvrđuje proxy, ne meri realan ACK rok, ne pregleda partner
ugovor i ne dozvoljava produkcioni prijem. Svih šest kapija je **PENDING (0/6)**.
Zvanični Garmin mehanizam autentifikacije pošiljaoca i dalje nedostaje:
`OFFICIAL_GARMIN_SENDER_SPEC_REQUIRED`.
