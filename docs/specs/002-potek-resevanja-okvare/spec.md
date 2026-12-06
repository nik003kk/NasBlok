# US-04 – Potek reševanja okvare (MVP)

Kot prijavitelj želim spremljati popravilo in potrditi, da je okvara odpravljena. Upravnik dodeli okvaro serviserju, serviser pa zabeleži potek in opravljeno delo.

## Sprejemni kriteriji

| Trenutni status | Kdo lahko ukrepa | Dejanje | Novi status |
|---|---|---|---|
| Prijavljeno | Upravnik te stavbe | Dodeli serviserja iz iste stavbe | Dodeljeno |
| Dodeljeno | Dodeljeni serviser | Začne delo | V delu |
| V delu | Dodeljeni serviser | Zaključi delo in vpiše poročilo o opravljenem delu | Zaključeno |
| Zaključeno | Prijavitelj | Potrdi odpravo okvare | Potrjeno |
| Zaključeno | Prijavitelj | Vrne v reševanje in vpiše obrazložitev | Vrnjeno |
| Vrnjeno | Dodeljeni serviser | Nadaljuje delo | V delu |

- Upravnik vidi prijave izbrane stavbe, stanovalec svoje, serviser pa samo tiste, ki so mu dodeljene v izbrani stavbi. Enak obseg velja za podrobnosti in zgodovino. Priloženo fotografijo lahko odpre uporabnik, ki sme videti prijavo.
- Poročilo serviserja in obrazložitev prijavitelja sta obvezna za ustrezni dejanji. Besedilo, sestavljeno samo iz presledkov, se šteje kot prazno.
- Uspešna sprememba statusa doda zapis s prejšnjim in novim statusom, imenom osebe, datumom, uro in morebitno opombo. Na strani okvare je zgodovina samo za branje. Zavrnjeno dejanje ne spremeni prijave ali zgodovine.
- Po potrditvi je postopek končan. Za vrnjeno okvaro ostane zadolžen isti serviser, ki lahko nadaljuje delo in odda novo poročilo.

Vir je [uporabniška zgodba US-04](../../05-uporabniske-zgodbe.md#us-04-potek-reševanja-okvare-mvp).
