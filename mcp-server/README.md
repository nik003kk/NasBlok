# NašBlok MCP

Lokalni strežnik uporablja [uradni Python SDK za MCP](https://github.com/modelcontextprotocol/python-sdk) in protokol stdio. Z računom agenta se prijavi prek `POST /api/auth/login` in nato uporablja obstoječi HTTP API NašBloka.

## Namestitev

Iz korena repozitorija z uporabo Pythona 3.12 zaženi:

```bash
python3.12 -m venv mcp-server/.venv
mcp-server/.venv/bin/python -m pip install -r mcp-server/requirements.txt
```

Za lokalni API zaženi NašBlok po [navodilih v AGENTS.md](../AGENTS.md). V izbranem okolju dodaj namenski račun za agenta. Za oddajo okvar naj ima v testni stavbi vlogo **OWNER** ali **TENANT**. Račun lahko ustvariš prek strani za registracijo z namenskim vabilom za to vlogo. V sveži lokalni testni bazi `python -m app.seed` iz mape `backend` pripravi enkratno lokalno vabilo `LASTNIK-TEST`. Pri registraciji uporabi svoj testni e-poštni naslov in geslo.

V terminalu, iz katerega boš zagnal Codex CLI, nastavi:

```bash
export NASBLOK_API_URL=http://127.0.0.1:8000
export NASBLOK_MCP_EMAIL=agent-mcp@nasblok.si
printf 'Geslo računa MCP: '
read -rs NASBLOK_MCP_PASSWORD
printf '\n'
export NASBLOK_MCP_PASSWORD
codex --no-daemon
```

E-pošto uskladi z računom, ki si ga ustvaril. `NASBLOK_API_URL` je naslov backenda brez `/api`. Če ga izpustiš, se uporabi `http://127.0.0.1:8000`. Za gostovani API uporabi njegov naslov HTTPS in ločen račun v tem okolju. Geslo ostane v okolju procesa in ga ne vpisuj v klepet ali projektne datoteke.

[Projektna konfiguracija Codexa](../.codex/config.toml) zažene strežnik iz projektnega virtualnega okolja in mu posreduje te tri spremenljivke. Z `--no-daemon` zaženeš Codex v okolju trenutnega terminala. Z `/mcp` preveri, ali je strežnik `nasblok` povezan. Odobritev za pisanje Codex zahteva pred klicem. Strežnik lahko zašeneš tudi neposredno z `mcp-server/.venv/bin/python mcp-server/server.py` kot proces stdio za odjemalca MCP.

## Orodja in vir

| Orodje | Argumenti | Učinek |
|---|---|---|
| `list_buildings` | Brez argumentov | Vrne članstva računa agenta z ID-jem stavbe, vlogo in morebitnim ID-jem stanovanja. |
| `list_issues` | `building_id` je pozitivno celo število. | Prebere okvare, ki so vidne računu v izbrani stavbi. |
| `create_issue` | `building_id` je pozitivno celo število. `title` ima od 1 do 200 znakov. `category` je `PLUMBING`, `ELECTRICAL`, `ELEVATOR`, `HEATING` ali `OTHER`. `urgency` je `LOW`, `NORMAL` ali `URGENT`. Izbirni `unit_id` je pozitivno celo število. | Odda prijavo brez fotografije. Če izpustiš `unit_id`, se prijava nanaša na skupni del. |

Vir `nasblok://data-model` opisuje povezave med stavbami, stanovanji in okvarami ter vloge in statuse. Backend pri vsakem klicu uveljavi pravice računa agenta.

## Primer uporabe z agentom

> Z orodjem `list_buildings` poišči mojo testno stavbo, v kateri sem lastnik ali najemnik. V njej prek `create_issue` prijavi »Test MCP: pušča pipa« v skupnem delu. Uporabi kategorijo `PLUMBING` in nujnost `NORMAL`. Nato z `list_issues` preveri, ali je med mojimi okvarami, in mi vrni njen ID in status. Če imam več primernih stavb, me vprašaj, katero naj uporabiš.

Pri uspešnem preizkusu oba klica za okvare vrneta isti ID, status pa je `REPORTED`.

V demonstraciji s Codex CLI je `list_buildings` vrnil stavbo Prešernova 12 (ID `1`) in članstvo `OWNER` za stanovanje 7. `create_issue` je v skupnem delu oddal prijavo »Demonstracija MCP: pušča pipa« s kategorijo `PLUMBING` in nujnostjo `NORMAL`. `list_issues` je potrdil prijavo z ID-jem `2` in statusom `REPORTED`.

V ločenem preizkusu z odjemalcem Python SDK je bil prebran tudi vir `nasblok://data-model`.
