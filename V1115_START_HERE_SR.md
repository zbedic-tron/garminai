# GarminAI Public v1.1.15 — Offline Durable ACK Preconditions Lab

Kodni paket na preglednoj GitHub grani, nije deployovan. Poslednja cloud/MCP potvrđena verzija: **v1.1.14**.

- 14 sintetičkih in-memory scenarija, bez realnog D1/Neon upisa.
- Novi GET `/garmin/ingress/ack-lab`; novi 19. MCP read-only `get_synthetic_ack_preconditions_lab`.
- Tek nakon uspešne GitHub Actions regresije i odobrenog merge-a očekuje se Render `/healthz` 1.1.15, ACK lab `LAB_PASS`, 14/14, zatim Refresh tools i MCP read-only provera.
- `BLOCKED` za produkciju, šest sender evidence kapija ostaje `PENDING`.
- Modelirani cutoff od 12 logičkih tick-ova **nije zvanični Garmin ACK rok**.

Budžet 0 EUR dodatno, bez stvarnih aktivnosti, live push-a, automatskog retry-ja, promena Cloudflare/Neon ili AI deljenja.
