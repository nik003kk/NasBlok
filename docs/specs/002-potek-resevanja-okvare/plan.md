# Tehnični načrt za US-04

## Izhodišče

Nadaljevanje poteka na veji `codex/us-04-potek-okvare` iz `origin/development`, ki že vsebuje US-03. Za PR je ciljna veja `development`. Obstoječi modeli `Issue`, `Contractor` in `IssueHistory` že podpirajo dodelitev, statuse, zapise z opombo in čas. Nova migracija za predlagano izvedbo ni potrebna.

## API in pravila

- Dopolni usmerjevalnik okvar in odzivne sheme. Za branje ponovno uporabi skupni filter vidnosti. Serviserjevo pravico omeji na članstvo v stavbi in dodelitev njegovemu profilu `Contractor`. Upravniku razkrij seznam serviserjev s profilom in vlogo `CONTRACTOR` v izbrani stavbi.
- Dodaj podrobnosti okvare z zgodovino, seznam serviserjev za dodelitev in en endpoint za izvedbo dovoljenega dejanja. Vhodna shema loči dodelitev, začetek dela, zaključek, potrditev in vrnitev. Strežnik določi ciljni status, izvajalca dejanja in čas.
- Pravico za vsako dejanje preveri ločeno od pravice do branja. Upravnik lahko dodeli okvaro, dodeljeni serviser vodi popravilo, samo dejanski prijavitelj lahko potrdi ali vrne zaključeno okvaro. Stanje, ki se ne ujema več s predpogojem dejanja, vrne HTTP 409.
- Pri spremembi zakleni vrstico okvare v PostgreSQL. Status, dodelitev in nov zapis `IssueHistory` shrani v isti transakciji. Tako dvojna oddaja ne ustvari podvojenega zapisa. Uporabi obstoječi status `REJECTED` za prikaz »Vrnjeno«.
- Pri novih prijavah zabeleži začetni status v isti transakciji kot prijavo. Pri obstoječih prijavah brez začetnega zapisa prikaži začetni dogodek iz datuma prijave in prijavitelja. Pri ostalih dogodkih prek `changed_by` preberi ime izvajalca, prek `created_at` pa čas dogodka. API izpostavi zgodovino za branje.

## Frontend

- Dopolni stran **Okvare** oziroma **Moje naloge**. Ohranita se obrazec US-03 in dostop do fotografij. Na podrobnostih dodaj statuse, zgodovino in obrazce za dejanja, ki so dovoljena glede na vlogo, stanje in uporabnika.
- Upravnik izbere serviserja, serviser odda poročilo, prijavitelj pa potrdi odpravo ali vpiše obrazložitev za vrnitev. Po uspešnem dejanju osveži podrobnosti in seznam. Ob HTTP 409 prikaži sporočilo in pridobi trenutno stanje.

## Preverjanje in PR

- S skillom `nasblok-api` preveri članstvo, dodelitev in pravice za vsako dejanje. S skillom `nasblok-tests` pokrij potek do potrditve, vrnitev in ponovni zaključek, neveljavne prehode, prazne opombe, nedovoljen dostop in ohranitev zgodovine po zavrnitvi. Na PostgreSQL preveri tudi sočasni zahtevi za isti prehod.
- S Playwright MCP preveri potek z upravnikom, serviserjem in prijaviteljem v lokalni testni bazi. Pred oddajo zaženi oba linta in oba niza testov iz `AGENTS.md`.
- Po pregledu načrta zapiši naloge v `tasks.md`. Po implementaciji odpri osnutek PR-ja v `development`, počakaj na CI in v opisu zabeleži uporabo skillov, orodje, model, uporabnikove posege in morebitne dopolnitve navodil.
