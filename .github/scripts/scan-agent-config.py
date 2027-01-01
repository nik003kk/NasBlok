"""Statically scan selected PR blobs and report locations without printing their contents."""

import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

SECRET_NAME = re.compile(r"token|password|secret|api[_-]?key|authorization", re.IGNORECASE)
REFERENCE = re.compile(r"^(?:Bearer )?\$\{(?:env:|input:)?[\w.-]+\}$")
PACKAGE_PIN = re.compile(r"@\d+\.\d+\.\d+(?:-[\w.-]+)?$|==\d+(?:\.\d+)+$")
SKILL_HEADER = "---\nname: agent-instructions\ndescription: Project agent instructions.\n---\n"


def scan_instructions(name, source):
    with tempfile.TemporaryDirectory() as temporary:
        skill = Path(temporary) / "agent-instructions"
        skill.mkdir()
        is_agent_instructions = name == "AGENTS.md"
        header = SKILL_HEADER if is_agent_instructions else ""
        (skill / "SKILL.md").write_text(header + source, encoding="utf-8")
        # Samo statična analiza izbranega besedila, brez izvedbe ukazov ali storitev iz PR-ja.
        result = subprocess.run(
            ["skill-scanner", "scan", str(skill), "--format", "json"],
            cwd=temporary,
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
        )
    header_lines = header.count("\n")
    findings = json.loads(result.stdout)["findings"]
    for finding in findings:
        rule = finding.get("rule_id", "SKILL_FINDING")
        severity = finding.get("severity", "UNKNOWN")
        rule = re.sub(r"[^A-Za-z0-9_./-]", "", rule)[:120]
        severity = re.sub(r"[^A-Z]", "", severity)[:20]
        line = finding.get("line_number")
        location = f", vrstica {max(1, line - header_lines)}" if isinstance(line, int) else ""
        yield f"{severity} {rule}{location}"


def scan_configuration(name, source):
    codex = name == "config.toml"
    config = tomllib.loads(source) if codex else json.loads(source)
    if not isinstance(config, dict):
        raise TypeError("Configuration must be an object")

    if codex and config.get("sandbox_mode") == "danger-full-access":
        yield "HIGH CODEX_FULL_ACCESS: peskovnik je izklopljen."
    if codex and config.get("approval_policy") == "never":
        yield "REVIEW CODEX_NO_APPROVAL: preveri politiko potrjevanja ukazov."

    servers = config.get("mcp_servers", {}) if codex else config.get("mcpServers", config.get("servers"))
    if not isinstance(servers, dict):
        raise TypeError("MCP configuration must define a server map")
    for index, server in enumerate(servers.values(), 1):
        location = f"MCP strežnik #{index}"
        if not isinstance(server, dict):
            raise TypeError("MCP server must be an object")

        url = server.get("url")
        if url:
            endpoint = urlsplit(url)
            if endpoint.scheme.lower() == "http" and endpoint.hostname not in (
                "localhost", "127.0.0.1", "::1",
            ):
                yield f"HIGH MCP_PLAINTEXT_TRANSPORT: {location} uporablja oddaljeni HTTP."
            if endpoint.username or endpoint.password:
                yield f"HIGH MCP_INLINE_CREDENTIAL: {location} ima prijavo v URL-ju."

        command = PurePosixPath(server.get("command", "").replace("\\", "/")).stem.lower()
        args = server.get("args", [])
        if command in {"sh", "bash", "zsh", "cmd", "powershell", "pwsh"}:
            yield f"REVIEW MCP_SHELL_COMMAND: {location} zažene ukazno lupino."
        if command in {"npx", "uvx", "bunx", "pipx"} and not any(
            isinstance(arg, str) and PACKAGE_PIN.search(arg) for arg in args
        ):
            yield f"REVIEW MCP_UNPINNED_PACKAGE: preveri pripeto različico za {location}."

        for field in ("env", "headers", "http_headers"):
            values = server.get(field, {})
            if any(
                SECRET_NAME.search(key) and isinstance(value, str) and value
                and not REFERENCE.fullmatch(value)
                for key, value in values.items()
            ):
                yield f"HIGH MCP_INLINE_CREDENTIAL: {location} ima vpisano vrednost v {field}."


def main(manifest):
    report = []
    incomplete = False
    inputs = json.loads(Path(manifest).read_text(encoding="utf-8"))
    for item in inputs:
        name = PurePosixPath(item["path"]).name
        label = ascii(item["path"])[:240]
        if item.get("removed"):
            report.append(f"{label} — odstranjeno.")
            continue
        try:
            if item.get("skipped"):
                raise ValueError("Blob exceeds the input limit or has an unsupported encoding")
            source = base64.b64decode(item["content"]).decode("utf-8")
            scanner = scan_instructions if name in {"SKILL.md", "AGENTS.md"} else scan_configuration
            findings = list(scanner(name, source))
            report.append(f"{label} — {len(findings)} ugotovitev.")
            report.extend(f"  - {finding}" for finding in findings)
        except (ValueError, KeyError, TypeError, AttributeError, OSError, subprocess.SubprocessError):
            incomplete = True
            report.append(f"{label} — pregled ni uspel (oblika, velikost ali izvedba skenerja).")

    result = "\n".join(report) or "Ni spremenjenih podprtih konfiguracij za pregled."
    if len(result) > 11500:
        result = result[:11500] + "\n[Povzetek je skrajšan. Celoten pregled je v dnevniku.]"
    print("\n".join(report) or result)
    if output := os.environ.get("GITHUB_OUTPUT"):
        with open(output, "a", encoding="utf-8") as handle:
            handle.write(f"report={json.dumps(result, ensure_ascii=False)}\n")
    return int(incomplete)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
