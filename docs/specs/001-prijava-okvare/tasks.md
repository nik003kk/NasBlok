# Izvedbene naloge za US-03

- [x] Dodaj model za priponko in novo migracijo Alembic za tabelo `issue_photos`. Za migracijo pridobi izrecno potrditev uporabnika. Lokalno preveri nadgradnjo in povrnitev.
- [x] Dodaj odvisnosti za multipart in preverjanje slik. Implementiraj oddajo, seznam in prenos zaščitene priponke po usmeritvah skilla `nasblok-api`. Ob zavrnjeni oddaji ne shrani prijave.
- [x] Odjemalcu API dodaj podporo za `FormData` in preveri, da obstoječi zahtevki JSON še delujejo.
- [x] Dopolni stran **Okvare** za stanovalca in upravnika, vključno s prikazom priponke, praznega seznama in napak pri oddaji.
- [x] Po skillu `nasblok-tests` preveri oddajo z in brez fotografije, mejo velikosti, napačno vrsto, pravice dostopa in začetni status.
- [x] S Playwright MCP preveri oddajo pri stanovalcu in prikaz nove prijave pri upravniku. Zaženi oba linta in oba niza testov iz `AGENTS.md`.
- [ ] Odpri osnutek PR-ja proti `main`. V opis vključi orodje in model, ročne posege in uporabo skillov. Spremljaj CI in predaj PR uporabniku v ročni pregled.
