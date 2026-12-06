---
name: nasblok-tests
description: Uporabi pri pisanju ali dopolnjevanju testov za uporabniške zgodbe, spremembe API-ja in popravke v NasBloku.
---

# Testi za NasBlok

1. Iz sprejemnih kriterijev ali opisa napake izpelji preverljive primere. Pri API-ju pokrij uspešen odziv, neveljaven vhod in zavrnjen dostop, kadar so del pogodbe. Pri zavrnjeni operaciji pisanja preveri, da se zapis ni shranil.
2. Backend teste dodaj v `backend/tests/test_*.py` in uporabi pytest. Za vzorec validacije glej `backend/tests/test_schemas.py`, za avtentikacijo pa `backend/tests/test_security.py`. Za teste končnih točk uporabi FastAPI `TestClient` s testnimi odvisnostmi za sejo baze ali prijavljenega uporabnika. Pri testih dostopa ohrani dejansko preverjanje vlog.
3. Frontend teste dodaj v `frontend/tests/*.test.mjs`. Uporabi `node:test` in `node:assert/strict`. Pri prestrezanju zahtevkov sledi `frontend/tests/api.test.mjs` in po testu obnovi nadomeščene globalne objekte.
4. Pred oddajo izvedi lint in teste po `AGENTS.md` ter zapiši rezultate.

Pri US-03 preveri oddajo brez fotografije in z veljavno fotografijo, zavrnitev neveljavne vrste ali velikosti na meji iz specifikacije, zavrnitev lokacije iz tujega stanovanja ter začetni status in vidnost prijave na seznamih stanovalca in upravnika.
