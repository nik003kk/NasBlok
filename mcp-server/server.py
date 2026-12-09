"""Stdio MCP server that uses the NašBlok HTTP API."""

import os
from typing import Annotated, Any, Literal

import httpx
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import Field, StringConstraints

mcp = MCPServer("NašBlok")

PositiveId = Annotated[int, Field(gt=0, strict=True)]
IssueTitle = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Category = Literal["PLUMBING", "ELECTRICAL", "ELEVATOR", "HEATING", "OTHER"]
Urgency = Literal["LOW", "NORMAL", "URGENT"]


def backend_request(method: str, path: str, *, form: dict[str, str] | None = None) -> Any:
    email = os.getenv("NASBLOK_MCP_EMAIL")
    password = os.getenv("NASBLOK_MCP_PASSWORD")
    if not email or not password:
        raise ToolError("Nastavi NASBLOK_MCP_EMAIL in NASBLOK_MCP_PASSWORD za račun agenta.")

    try:
        base_url = httpx.URL(os.getenv("NASBLOK_API_URL", "http://127.0.0.1:8000"))
    except httpx.InvalidURL:
        raise ToolError("NASBLOK_API_URL ni veljaven naslov API-ja.") from None
    loopback = base_url.host in {"localhost", "127.0.0.1", "::1"}
    allowed_scheme = base_url.scheme == "https" or (base_url.scheme == "http" and loopback)
    if (
        not allowed_scheme or not base_url.host or base_url.userinfo or base_url.query
        or base_url.fragment or base_url.path != "/"
    ):
        raise ToolError("NASBLOK_API_URL mora biti izvor HTTPS ali lokalni HTTP brez poti.")

    try:
        with httpx.Client(base_url=base_url, timeout=10, follow_redirects=False, trust_env=False) as client:
            login = client.post("/api/auth/login", json={"email": email, "password": password})
            if login.status_code in {401, 403, 422}:
                raise ToolError("Prijava MCP računa ni uspela. Preveri nastavitve računa.")
            if login.status_code != 200:
                raise ToolError(f"NašBlok prijava ni uspela (HTTP {login.status_code}).")
            try:
                token = login.json()["access_token"]
                if not isinstance(token, str) or not token:
                    raise ValueError
            except (TypeError, KeyError, ValueError):
                raise ToolError("NašBlok ni vrnil veljavnega dostopnega žetona.") from None
            response = client.request(
                method, path, headers={"Authorization": f"Bearer {token}"}, data=form,
            )
    except httpx.RequestError:
        raise ToolError("Povezava z API-jem NašBloka ni uspela.") from None

    if not response.is_success:
        message = {
            401: "Prijava računa agenta ni več veljavna.",
            403: "Račun agenta nima pravic za to dejanje v izbrani stavbi.",
            404: "Zahtevani zapis ni na voljo.",
            422: "API je zavrnil podatke. Preveri polja in članstvo računa.",
        }.get(response.status_code, f"API je vrnil HTTP {response.status_code}.")
        raise ToolError(message)
    try:
        return response.json()
    except ValueError:
        raise ToolError("API ni vrnil pričakovanega odgovora JSON.") from None


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def list_buildings() -> list[dict[str, Any]]:
    """Vrne ID-je, imena stavb, vloge in stanovanja iz članstev računa agenta."""
    return backend_request("GET", "/api/auth/me")["memberships"]


@mcp.tool(annotations=ToolAnnotations(readOnlyHint=True, openWorldHint=False))
def list_issues(building_id: PositiveId) -> list[dict[str, Any]]:
    """Prebere vidne okvare v stavbi. Za ID stavbe uporabi list_buildings."""
    return backend_request("GET", f"/api/buildings/{building_id}/issues")


@mcp.tool(annotations=ToolAnnotations(
    readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False,
))
def create_issue(
    building_id: PositiveId,
    title: IssueTitle,
    category: Category,
    urgency: Urgency,
    unit_id: PositiveId | None = None,
) -> dict[str, Any]:
    """Odda prijavo okvare brez fotografije kot lastnik ali najemnik.

    Izpusti unit_id za skupni del. Za okvaro v stanovanju uporabi ID svojega
    stanovanja iz list_buildings. Vrne ustvarjeno prijavo s statusom REPORTED.
    """
    form = {
        "title": title,
        "category": category,
        "urgency": urgency,
        "location": "unit" if unit_id is not None else "common",
    }
    if unit_id is not None:
        form["unit_id"] = str(unit_id)
    return backend_request("POST", f"/api/buildings/{building_id}/issues", form=form)


@mcp.resource(
    "nasblok://data-model",
    name="Podatkovni model NašBloka",
    description="Povezave med stavbami, stanovanji, članstvi, serviserji in okvarami.",
    mime_type="text/markdown",
)
def data_model() -> str:
    """Vrne kontekst za pravilno uporabo identifikatorjev in statusov."""
    return """# Podatkovni model NašBloka

- Stavba ima stanovanja in članstva uporabnikov. Vloga velja za posamezno stavbo.
- Članstvo vsebuje building_id, role in izbirni unit_id. Ista oseba ima lahko več članstev.
- Okvara ima building_id, prijavitelja in izbirni unit_id. Prazen unit_id pomeni skupni del.
- Lastnik ali najemnik lahko odda prijavo in vidi svoje prijave. Upravnik vidi prijave
  svoje stavbe. Serviser vidi le okvare, dodeljene njegovemu profilu v isti stavbi.
- Nova okvara ima status REPORTED. Potek reševanja uporablja ASSIGNED, IN_PROGRESS,
  RESOLVED in CONFIRMED. REJECTED pomeni, da je prijavitelj okvaro vrnil v reševanje.
- Pri oddaji in branju veljajo pravice računa, s katerim je povezan MCP strežnik.
"""


if __name__ == "__main__":
    mcp.run(transport="stdio")