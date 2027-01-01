# NašBlok
[![NasBlok CI/CD](https://github.com/nik003kk/NasBlok/actions/workflows/ci-cd.yml/badge.svg?branch=main)](https://github.com/nik003kk/NasBlok/actions/workflows/ci-cd.yml)

NašBlok je spletna aplikacija za upravljanje večstanovanjske stavbe. Stanovalci v njej prijavljajo okvare in spremljajo njihovo reševanje, lastniki glasujejo o sklepih stavbe, upravnik pa objavlja obvestila in okvare dodeljuje serviserjem. Tako komunikacija v bloku ne poteka več na papirju, po telefonu in v WhatsApp skupinah, ampak na enem mestu.

Uporabniške vloge: etažni lastnik, najemnik, predstavnik lastnikov, upravnik in serviser.

## Tehnologije

- **Frontend:** React, Vite, Tailwind CSS
- **Backend:** Python, FastAPI
- **Podatkovna baza:** PostgreSQL, SQLAlchemy, Alembic
- **Avtentikacija:** JWT, bcrypt
- **E-pošta:** fastapi-mail, Mailpit (razvoj), Brevo
- **Lokalni razvoj:** Docker, Git in GitHub

## Struktura projekta

```
├── frontend/   React aplikacija
├── backend/    FastAPI strežnik
└── docs/       dokumentacija projektas
```

## Dokumentacija

- [Zasnova rešitve](docs/01-zasnova-resitve.md)
- [Funkcionalnosti in obseg](docs/02-funkcionalnosti-in-obseg.md)
- [Podatkovni model](docs/03-podatkovni-model.md)
- [Arhitektura in tehnološki sklad](docs/04-arhitektura-in-tehnoloski-sklad.md)
- [Uporabniške zgodbe](docs/05-uporabniske-zgodbe.md)
- [Wireframi](docs/06-wireframes.md)
- [Arhitekturne odločitve (ADR)](docs/adr/)



## Agentno programiranje

Za razvoj s pomočjo agenta uporabljamo **OpenAI Codex**. V namizni aplikaciji Codex odpri koren repozitorija NašBlok kot projekt in začni nov klepet. Če uporabljaš Codex CLI, v korenu repozitorija zaženi `codex`. V zaupanja vrednem projektu preglej in potrdi projektni hook v `/hooks`.

- [AGENTS.md](AGENTS.md) vsebuje navodila za zagon, lint in teste, konvencije in meje dovoljenih sprememb.
- [.agents/skills/](.agents/skills/) vsebuje skilla `nasblok-api` za končne točke FastAPI in `nasblok-tests` za teste po konvencijah projekta.
- [.codex/config.toml](.codex/config.toml) določa profil dovoljenj in Playwright MCP za preverjanje uporabniških tokov v brskalniku. Playwright MCP uporablja Node.js in nameščeni Chrome.
- [.codex/hooks.json](.codex/hooks.json) po urejanju s `apply_patch` sproži preverjanje spremenjenih izvornih datotek. [.codex/rules/](.codex/rules/) vsebuje omejitve za nevarne ukaze.
- [Specifikacija US-03](docs/specs/001-prijava-okvare/spec.md), [tehnični načrt](docs/specs/001-prijava-okvare/plan.md) in [izvedbene naloge](docs/specs/001-prijava-okvare/tasks.md) so primer specifikacijskega razvoja z agentom.

## Produkcijska namestitev

Aplikacija NašBlok je javno dostopna na naslednjih naslovih:

- **Frontend (React):** https://nasblok-frontend.pages.dev
- **Backend (FastAPI):** https://nasblokbackend-production.up.railway.app
- **API dokumentacija:** https://nasblokbackend-production.up.railway.app/docs

Frontend je nameščen na Cloudflare Pages, backend in podatkovna baza PostgreSQL pa na platformi Railway.

Frontend se z backendom povezuje prek okoljske spremenljivke `VITE_API_URL`. Backend za povezavo s podatkovno bazo uporablja `DATABASE_URL`.

## CI/CD – GitHub Actions

Projekt uporablja avtomatiziran CI/CD cevovod, definiran v datoteki `.github/workflows/ci-cd.yml`.

Cevovod vsebuje štiri faze:

1. **Lint** – preverjanje kakovosti kode z ESLint za frontend in Ruff za backend.
2. **Build** – gradnja React aplikacije, preverjanje Python kode, priprava backend paketa in gradnja Docker slike. Rezultati se shranijo kot GitHub Actions artefakti.
3. **Test** – izvajanje avtomatiziranih frontend in backend testov ter priprava poročil o pokritosti kode.
4. **Deploy** – po uspešnih fazah Lint, Build in Test se ob pushu v vejo `main` izvedeta objava frontenda na Cloudflare Pages in namestitev backenda na Railway. Uporabijo se artefakti iz faze Build, brez ponovne gradnje.

### Sprožilci cevovoda

- **Pull Request v `main` ali `development`:** izvedejo se Lint, Build in Test.
- **Push v `main`:** po uspešnih preverjanjih se izvede tudi Deploy.

Veja `main` je zaščitena z obveznimi preverjanji Lint, Build in Test. Za PR v `main` je preverjanje **Test** uspešno le, če uspejo testi enot, E2E in MegaLinter.

Playwright preveri pet uporabniških tokov v Chromiumu s FastAPI in ločeno bazo PostgreSQL.

1. Prijava najemnika po neuspelem poskusu, osvežitev seje, preverjanje dostopa in odjava.
2. Registracija lastnika z vabilom ter preverjanje stavbe in stanovanja po ponovni prijavi.
3. Ustvarjanje stavbe, dodajanje in preimenovanje stanovanja ter preverjanje po osvežitvi.
4. Oddaja okvare s fotografijo, ki jo upravnik odpre.
5. Dodelitev okvare serviserju, zaključek s poročilom in potrditev prijavitelja.

Ob neuspelem E2E-testu Playwright shrani posnetek WebM. CI ga naloži in v komentarju PR objavi povezavo za prenos. Ob neuspešni analizi vključi tudi povzetek MegaLinterja in povezavo do celotnega poročila. Za PR-je iz fork repozitorijev komentar objavi workflow `NasBlok PR reports`, ko je ta že na privzeti veji.

ESLint in Ruff analizirata spremenjene datoteke. Semgrep primerja ugotovitve z osnovo PR-ja ter poleg varnostnih pravil preveri prezrte izjeme, nedokončane implementacije in preskočene ali izločene teste. JSCPD pade že ob prvi novi podvojitvi z najmanj 10 vrsticami in 80 žetoni. Trivy pregleda pakete iz datotek `package-lock.json` in razrešene Python odvisnosti, vključno s tranzitivnimi, ter pade ob ugotovitvah stopnje HIGH ali CRITICAL.

#### Lokalni zagon E2E

Po namestitvi projektnih odvisnosti zaženi ukaze iz korena repozitorija. Playwright sam zažene frontend in backend, zato morata biti njuni vrati 5173 in 8000 prosti. Vsak zagon potrebuje svežo testno bazo, saj registracija porabi enkratno vabilo.

```bash
docker compose up -d db
nasblok_e2e_db="nasblok_e2e_$(date +%s)"
docker compose exec -T db createdb -U nasblok "$nasblok_e2e_db"
export DATABASE_URL="postgresql+psycopg://nasblok:nasblok@127.0.0.1:5433/$nasblok_e2e_db"
source backend/venv/bin/activate
(cd backend && python -m alembic upgrade head && python -m app.seed)
npm ci --prefix e2e
(cd e2e && npx playwright install chromium && npm test)
```

Občutljivi podatki za produkcijsko objavo so shranjeni v GitHub Actions Secrets, javne konfiguracijske vrednosti pa v GitHub Actions Variables.
