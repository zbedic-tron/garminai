# GarminAI Public v1.1.19 — ručni GitHub upload (DELTA)

**VAŽNO:** Ovo je diferencijalni ZIP sa *punim sadržajem izmenjenih fajlova*, ne kompletan repo i ne ZIP koji treba uploadovati kao jedan fajl. Pripremljen je iz prethodno korisnički dostavljenog `garminai-main.zip` (v1.1.17) uz primenu već korišćenog v1.1.18 delta paketa. **Ne koristi se GitHub konektor.**

## Koraci (isti kao ranije)

1. Raspakuj ovaj ZIP u praznu fasciklu. Nemoj uploadovati ZIP datoteku; uploaduj **fajlove iz nje, sa njihovim putanjama**, na odgovarajuća mesta u repozitorijumu `zbedic-tron/garminai`. Novi fajlovi idu na iste relativne putanje kao u paketu, postojeći fajlovi se zamenjuju.
2. Uradi ručni **commit na `main`**, kao do sada. Pre commita proveri da nijedan fajl nije završio pod dodatnom fasciklom ili pogrešnim nazivom. Postoji i bezbednija opcija ručne grane/PR, ako želiš prvo potvrdu CI-ja.
3. GitHub Actions workflow `GarminAI v1.1.19 offline regression` treba da prođe. Ako padne, proveravamo log pre daljih promena; ne uključujemo stvarni Garmin push.
4. Render status `Live` i zatim:
   - `/healthz` → `version=1.1.19`, `status=ok`
   - `/garmin/ingress/release-gate` → `STATIC_GATE_PASS` (sam modul provere je v1.1.18)
   - `/garmin/ingress/evidence-readiness` → `preflight_status=POLICY_PREFLIGHT_PASS`, `status=REVIEW_REQUIRED`, `evidence_gates_verified=0`, `evidence_gates_total=6`, `production_readiness=BLOCKED`
5. U ChatGPT GarminAI MCP: **Refresh tools**. Očekujemo 23 alata i novi read-only `get_garmin_sender_evidence_readiness`; direktna provera mora vratiti authenticated/subject-scoped pristup i 0/6. Pošalji mi rezultat provere.

`POLICY_PREFLIGHT_PASS` znači da je **shema praznog dokaznog obrazca** ispravna. Ne potvrđuje nijednu Garmin dokaznu kapiju i ne dokazuje autentičnost webhook pošiljaoca.

**Bezbednost:** 0 € dodatnih troškova. Nema Garmin stvarnih aktivnosti, live push-a, AI deljenja, automatskog retry-ja, novih tajni, env promena, Neon/D1/Cloudflare migracija ili pristupa GitHub-u od strane asistenta. Samo postojeći HTTP GET i autentifikovani read-only MCP.
