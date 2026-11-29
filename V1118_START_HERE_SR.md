# GarminAI Public v1.1.18 — Offline builder (bez GitHub konektora)

**Poslednja potvrđena verzija: v1.1.17.** Ovaj početni paket sadrži kod, sigurnosne testove i offline builder. **Nije ZIP koji treba direktno uploadovati na GitHub.** Builder prvo mora dobiti lokalni ZIP aktuelnog repozitorijuma da bi bezbedno napravio pune izmenjene fajlove v1.1.18.

## Najjednostavnije: pošalji mi repo ZIP

Na GitHubu, dok si prijavljen, otvori svoj repozitorijum `zbedic-tron/garminai`, izaberi **Code → Download ZIP**, pa taj ZIP dodaj u ovaj ChatGPT razgovor. Ja ću ga obraditi **isključivo lokalno** i pripremiti konačan paket za ručni upload, bez pristupanja GitHub-u.

## Alternativa: sam pokreni builder na Windowsu

1. Ručno preuzmi `garminai-main.zip` putem **Code → Download ZIP**.
2. Raspakuj ovaj pripremni paket u posebnu fasciklu, na primer `D:\Downloads\GarminAI-v1.1.18-Builder`.
3. U toj fascikli otvori PowerShell i pokreni:

   `py -3 .\Build-V1118-UploadReady.py --repo-zip "D:\Downloads\garminai-main.zip"`

4. Ako builder javi `PASS`, dobićeš `GarminAI-Public-v1.1.18-GitHub-Upload-Ready-Delta.zip` u istoj fascikli. **Tek taj generisani ZIP** koristi za ručni GitHub upload. Ako piše `SAFETY STOP`, ne forsiraj izmene nego mi pošalji poruku greške.

Builder ne radi nikakav internet zahtev, ne pristupa GitHub-u, Garminu, Renderu, Neonu ili Cloudflare-u i **ne menja originalni ZIP**. Pre upisa izlaza proverava verziju 1.1.17, postojeći lockdown, svih sedam push ruta i 21 MCP alat. Rezultat sadrži manje od 100 fajlova. Potreban je Python 3 na Windowsu (`py -3`).

## Šta je u paketu

- `public/garminai_public/garmin_release_gate_v1118.py` i njegov test — proveravaju da budući commit nije oslabio push blokade.
- `public/garminai_public/garmin_release_gate_http_v1118.py` i integracioni test — GET read-only dijagnostika i zaštita privatnog MCP identiteta.
- Dokumentacija, kanonski dosije za v1.1.18 i offline builder koji povezuje HTTP, 22. MCP alat i sve verzijske regresione provere.

**Nema automatskog GitHub pristupa niti novih troškova.** Garmin produkcioni prijem ostaje `BLOCKED` (šest dokaznih kapija je PENDING); ne uključivati live push niti AI deljenje.
