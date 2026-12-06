# Navodila za agente v NasBloku

## Namestitev in lokalni zagon

Uporabi Node.js 22, Python 3.12 in Docker Compose. Naslednje ukaze zaženi iz korena repozitorija, vsak blok v svojem terminalu.

PostgreSQL in Mailpit:

```bash
docker compose up -d
```

FastAPI na vratih 8000:

```bash
cd backend
python3.12 -m venv venv
source venv/bin/activate
python -m pip install -r requirements-test.txt ruff
export DATABASE_URL=postgresql+psycopg://nasblok:nasblok@localhost:5433/nasblok
alembic upgrade head
uvicorn app.main:app --reload
```

Povezava uporablja lokalna razvojna vrata iz `docker-compose.yml`. Migracije zaženi samo nad lokalno razvojno bazo. Podrobnosti zagona na Windows so v [ZAGON.md](ZAGON.md).

React na vratih 5173:

```bash
cd frontend
npm ci
npm run dev
```

## Lint in testi

Pred oddajo spremembe agent sam izvede vse štiri ukaze in sporoči rezultate. Če katerega ne more zagnati, navede razlog.

```bash
(cd frontend && npm run lint)
(cd frontend && node --test tests/*.test.mjs)
(cd backend && venv/bin/python -m ruff check .)
(cd backend && venv/bin/python -m pytest -q tests/)
```

## Struktura in dokumentacija

- `frontend/src/` vsebuje React aplikacijo. Strani so v `pages/`, skupne komponente v `components/`, avtentikacija v `auth/`, klici API pa v `api.js`. Testi so v `frontend/tests/`.
- `backend/app/` vsebuje FastAPI aplikacijo, usmerjevalnike v `routers/`, Pydantic sheme v `schemas.py` in SQLAlchemy modele v `models.py`. Testi so v `backend/tests/`, migracije pa v `backend/alembic/`.
- Pred spremembo uporabniškega toka preberi [uporabniške zgodbe](docs/05-uporabniske-zgodbe.md), pri delu na uporabniškem vmesniku pa še [žične modele](docs/05-wireframes.md).
- Pred arhitekturno spremembo ali izbiro tehnologije preberi ustrezne [ADR-je](docs/adr/) in [opis arhitekture](docs/04-arhitektura-in-tehnoloski-sklad.md). Pred spremembo modelov preberi [podatkovni model](docs/03-podatkovni-model.md).

## Konvencije

- Python uporablja `snake_case` za module, funkcije in spremenljivke, `PascalCase` za razrede in štiri presledke za zamike. Upoštevaj Ruff nastavitve v `backend/pyproject.toml`.
- React uporablja datoteke `.jsx` in `PascalCase` za komponente in strani, `camelCase` za funkcije in spremenljivke ter predpono `use` za hooke. Upoštevaj ESLint nastavitve in obstoječi slog JavaScript.
- Teste za backend poimenuj `test_*.py`, za frontend pa `*.test.mjs`.

## Meje sprememb

- Brez izrecne potrditve uporabnika ne spreminjaj migracij ali konfiguracije Alembic, datotek v `.github/workflows/`, konfiguracije okolja (vključno z `.env.example`) ali konfiguracije namestitve in uvajanja (`docker-compose.yml`, `backend/Dockerfile`).
- Vrednosti iz datotek `.env`, zasebnih ključev in drugih skrivnosti ne beri, izpisuj ali dodajaj v Git. Za razvoj uporabi javno predlogo in lokalne razvojne nastavitve.
- Ohrani obstoječe uporabnikove spremembe. Obstoječih sprememb v `frontend/package-lock.json` in nesledene datoteke `backend/coverage.xml` ne prepiši ali vključi v PR.

## Codexova preverjanja in omejitve

- V zaupanja vrednem projektu ponovno odpri sejo, da Codex naloži projektno konfiguracijo. Pred prvim zagonom preglej in potrdi hook v `/hooks`. Hook iz `.codex/hooks.json` po `apply_patch` požene ESLint ali Ruff nad obstoječimi izvornimi datotekami iz popravka. Zato za urejanje izvorne kode uporabljaj `apply_patch`. Ob oddaji izvedi še vsa štiri preverjanja iz razdelka »Lint in testi«.
- Profil `nasblok` v `.codex/config.toml` omeji dostop do navedenih vzorcev za `.env` in zasebne ključe v delovnem prostoru. Javna predloga `.env.example` je dosegljiva.
- Pravila v `.codex/rules/nasblok.rules` blokirajo navedene predpone ukazov za rekurzivno brisanje in prisilni `git push`. Ne uporabljaj prisilnega pošiljanja, prisilnega rekurzivnega brisanja ali njunih različic.
