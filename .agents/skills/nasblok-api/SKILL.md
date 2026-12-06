---
name: nasblok-api
description: Uporabi pri dodajanju ali spreminjanju končnih točk FastAPI v NasBloku, posebej pri dostopu do podatkov stavbe, preverjanju vlog in nalaganju datotek.
---

# Končne točke FastAPI v NasBloku

1. Preberi sprejemne kriterije v specifikaciji ali v `docs/05-uporabniske-zgodbe.md`. Primerjaj `docs/03-podatkovni-model.md` z modeli v `backend/app/models.py`. Če potrebuješ migracijo, jo navedi v načrtu in pred urejanjem pridobi potrditev v skladu z `AGENTS.md`.
2. Sledi vzorcu iz `backend/app/routers/buildings.py`. Uporabi predpono `/api`, Pydantic sheme iz `backend/app/schemas.py` in obstoječo odvisnost za sejo baze. Nov usmerjevalnik registriraj v `backend/app/main.py`.
3. Uporabi `get_current_user` in po potrebi `require_building_role` iz `backend/app/deps.py`. Dostop do zapisov omeji na stavbo in, kjer to zahteva zgodba, na prijavljenega uporabnika. Identiteto prijavitelja in začetni status določi na strežniku.
4. Uskladi pogodbo z `frontend/src/api.js`. Pri nalaganju datotek ohrani obstoječo obdelavo JSON in dodaj podporo za `FormData`. Brskalnik naj sam nastavi `Content-Type` z mejo večdelnega zahtevka. Vrsto in velikost datoteke preveri na strežniku.
5. Preveri pogodbo, pravice dostopa in odzive pri neveljavnem vhodu z ukazi iz `AGENTS.md`.
6. Pri spremembi statusa preveri pravico do dejanja ločeno od vidnosti zapisa. Če se status lahko spreminja sočasno, preveri predpogoj pod zaklepom vrstice. Status in zapis zgodovine shrani v isti transakciji.

Pri US-03 stanovalec vidi svoje prijave, upravnik pa prijave svoje stavbe. Lokacija v stanovanju mora pripadati stanovalcu, fotografija je neobvezna, nova prijava pa dobi status »prijavljeno«.
