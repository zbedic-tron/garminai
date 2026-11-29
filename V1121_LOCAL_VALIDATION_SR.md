# Lokalna regresija — GarminAI v1.1.21 (29.11.2026.)

Osnova: korisnikov ručno poslat `garminai-main.zip` rekonstruisan redom
v1.1.18, v1.1.19, v1.1.20, zatim pripremljena nova v1.1.21 delta; **bez
ikakvog GitHub pristupa**.

- 471 Python PASS, 434 podtesta (unutar 471 testova, ne sabirati);
  7 Python MCP-zavisnih testova nije izvršeno jer nema lokalnog `mcp` paketa.
- 48 Node/Edge PASS.
- 63 OAuth/browser PASS (7 + 8 + 31 + 17).
- 36/36 sintetičkih negativnih scenarija detektovano; fail-open stuba
  (detektor lažno uvek vraća PASS) prijavljuje svih 36 kao neuspešne.
- `/healthz` u izvoru: 1.1.21; read-only endpoint i MCP definicija registrovani.
- Bez stvarnog Garmin HTTP zahteva, pristupa bazi, migracija, upisa i promena
  produkcije. **Nema cloud ili CI potvrde dok ih korisnik ne priloži.**
