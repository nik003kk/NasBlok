---
name: nasblok-review-compliance
description: Preglej spremembe iz enega PR-ja NasBloka in preveri skladnost s sprejemnimi kriteriji, specifikacijami ter sprejetimi ADR-ji. Uporabi ob zahtevi za pregled PR-ja ali njegove združitve.
---

# Pregled skladnosti PR-ja NasBloka

1. Zabeleži številko oziroma URL PR-ja in primerjana commita. Pridobi opis, seznam spremenjenih datotek in dejanski diff PR-ja. Če delaš lokalno, uporabi diff od skupnega prednika osnovne in izvorne veje do izvorne veje. Pri merge commitu lahko primerjaš prvega starša z merge commitom. Datoteke odpri pri pregledani reviziji, da so številke vrstic sledljive.
2. Iz opisa PR-ja, poti in vedenja izberi ustrezne zgodbe iz `docs/05-uporabniske-zgodbe.md`, sprejemne kriterije iz `docs/specs/*/spec.md` in sprejete odločitve iz `docs/adr/`. Pri arhitekturnih spremembah poglej tudi `docs/04-arhitektura-in-tehnoloski-sklad.md`. Načrt in seznam nalog uporabi za razlago izvedbe. Če se relevantni viri razhajajo, razhajanje navedi.
3. Zahteve poveži z dejanskimi vstopnimi točkami, preverjanji pravic, shranjevanjem in uporabniškim izidom, kjer so del spremembe. Preberi potrebne dele okoli diffa in relevantne teste. Odstopanje pripiši PR-ju, kadar ga ta uvede ali spremeni zadevno vedenje. Za nepotrjeno zahtevo navedi, kateri dokaz ali odločitev manjka.
4. Vrni kratek povzetek z obsegom, preverjenimi zahtevami in izidom. Za vsako potrjeno odstopanje navedi `pot:vrstica`, konkretno zahtevo ali ADR, opazovano vedenje ter predlagani popravek. Nejasno ali manjkajočo dokumentacijo ter nedostopne dokaze označi kot **Ni mogoče presoditi** in dodaj vprašanje, s katerim bi vrzel razrešili.

Pregled naj ostane vezan na ta PR. Če je naročena tudi objava ugotovitev, za issue uporabi samo potrjena odstopanja in v opisu vključi povezavo do PR-ja ter zgornje podatke. Povzetek vrni tudi, kadar odstopanj ni.
