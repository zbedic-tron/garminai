# GarminAI Public v1.1.15 — Offline Durable ACK Preconditions Lab (PLAN)

**Status:** Kod implementiran na preglednoj grani, nije cloud deployovan; CI rezultate proveriti zasebno. Polazna tačka: cloud/MCP v1.1.14 potvrđen u read-only obimu. Garmin produkciona spremnost i dalje BLOCKED.

## Cilj

Bez pretpostavki o zvaničnom Garmin sender-auth protokolu, deterministički dokazati offline **logičke preduslove** za uspešnu potvrdu trajnog prijema koristeći samo izmišljene događaje, mock D1 skladište i kontrolisani sat. Nije dozvoljeno pretvarati laboratorijski rezultat u produkcionu evidenciju.

## Prihvatni kriterijumi

1. Samo `SYNTHETIC_*` fixture; ne koristiti Garmin payload, korisnički nalog, token, partner NDA dokument, IP opseg ili spoljne mrežne zahteve.
2. Kandidat za laboratorijski ACK je moguć tek kada su u simulaciji istiniti svi preduslovi: provera izvora, vlasništva, validnost payloada, uspešan trajni commit i readback identičnog digesta. Nema uspešnog ACK-a pre potvrđenog upisa.
3. Duplirani događaj sa istim digestom mora biti idempotentan; isti event ID sa različitim digestom mora biti odbijen. Simulirani rollback, neuspešan commit, spor readback i time-out vraćaju neuspeh.
4. Simulirani clock i cutoff se eksplicitno označavaju kao **laboratorijski parametri**, ne „Garmin zvanični rok“.
5. Postojećih sedam `/garmin/push/*` POST ruta i dalje vraća 503; `production_readiness=BLOCKED`, šest v1.1.14 kapija i dalje PENDING; nijedan testni prekidač ili live retry nije aktiviran.
6. Puna Python + Node + OAuth CI regresija mora biti PASS na preglednoj grani pre merge-a.

## Šta nije obuhvaćeno

Nema Garmin real webhook autentifikacije, live HTTP prijema, dostupnosti Render Free servera, potvrde stvarnog Garmin SLA, Neon/D1 produkcionih upisa, novih migracija, Cloudflare deploymenta, tajni, automatskog retry-ja ili AI deljenja. Sva zvanična partner-auth i ugovorna dokumentacija ostaje zaseban dokazni zahtev.

Javne reference (nisu zvanična specifikacija Garmin webhook autentifikacije): https://developerportal.garmin.com/developer-programs/connect-developer-api ; https://developer.garmin.com/gc-developer-program/overview/ ; https://developers.cloudflare.com/workers/platform/limits/ ; https://developers.cloudflare.com/changelog/post/2026-09-01-d1-free-tier-limit-enforcement/ .

**Budžet:** 0 EUR dodatno. **Sadašnja verzija:** v1.1.14 verifikovana; v1.1.15 samo planirana.
