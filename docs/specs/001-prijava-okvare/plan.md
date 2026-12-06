# Tehnični načrt za US-03

## Podatki in fotografije

- Uporabi obstoječi model `Issue` in njegove enume. `unit_id = NULL` pomeni skupni del. Stanovanje preveri prek članstva uporabnika v izbrani stavbi. Osnovna migracija že vsebuje tabelo `issues`.
- Fotografijo shrani v novo tabelo `issue_photos` v PostgreSQL. Ključ je hkrati tuji ključ na prijavo, zato ima prijava največ eno fotografijo. Tabela vsebuje vrsto vsebine in binarne podatke. Tako sta prijava in fotografija shranjeni v isti transakciji, seznami pa ne berejo binarnih podatkov.
- Za tabelo je potrebna nova migracija Alembic. Začetno migracijo pusti nedotaknjeno. Pred izdelavo migracije pridobi izrecno potrditev uporabnika.

## API

- Dodaj usmerjevalnik FastAPI. `POST /api/buildings/{building_id}/issues` sprejme multipart obrazec z obveznimi polji in neobvezno fotografijo. Za obdelavo multipart dodaj `python-multipart`, za preverjanje dejanske slike pa Pillow. Vrsto preveri iz vsebine, velikost pa z omejenim branjem. Predlagana natančna meja je 5.000.000 bajtov, pri kateri se datoteka že zavrne.
- Oddaja je dovoljena vlogama `OWNER` in `TENANT` v izbrani stavbi. Obstoječi predstavniki imajo tudi vlogo `OWNER`. Prijavitelja, datum in status `REPORTED` določi strežnik.
- `GET /api/buildings/{building_id}/issues` vrne prijave od najnovejše. Upravnik vidi prijave izbrane stavbe, stanovalec pa le svoje. Če ima uporabnik obe vlogi, za seznam veljajo pravice upravnika.
- `GET /api/buildings/{building_id}/issues/{issue_id}/photo` uveljavi enake pogoje vidnosti kot seznam. Fotografijo vrne z ugotovljeno vrsto vsebine. Zavrnjena oddaja ne ustvari zapisa ali priponke.

## Frontend

- Dopolni obstoječo stran **Okvare** in uporabi izbrano stavbo iz `useAuth`. Stanovalcu prikaži obrazec in seznam, upravniku seznam prijav stavbe. Upoštevaj žična modela za oddajo in pregled okvar.
- V `frontend/src/api.js` ohrani obstoječe zahtevke JSON in omogoči `FormData`. Za prikaz zaščitene priponke uporabi zahtevek z obstoječo avtentikacijo. Seznam osveži po oddaji in ob preklopu stavbe.

## Preverjanje in oddaja

- S skillom `nasblok-api` preveri članstvo za oddajo, obseg seznama in dostop do fotografije. S skillom `nasblok-tests` pripravi teste veljavnih oddaj, mejne velikosti, napačne vsebine, tujega stanovanja, izolacije med stavbami in pravilne vidnosti.
- Z Playwright MCP preveri tok stanovalca in prikaz nove prijave upravniku. Pred oddajo zaženi oba linta in oba niza testov iz `AGENTS.md`.
- Po pregledu načrta razdeli izvedbo v `tasks.md`. Po implementaciji odpri osnutek PR-ja proti `main`, spremljaj CI in v opisu zabeleži uporabo skillov, orodje, model ter ročne posege. Uporabnik opravi ročni pregled PR-ja.
