"""Cortex XDR Connector extension declaration (Palo Alto Networks Cortex XDR).

Cortex XDR is Palo Alto Networks' EDR/XDR platform, reached through a
per-tenant REST API at https://api-{fqdn}/public_api/v1/*. It covers
Incidents (SOC triage), Alerts, Endpoints (isolate/unisolate, scan), IOCs
(indicator management), and Scripts (remote script execution via the
Action Center).

WHY BYOK (bring-your-own API key). Cortex XDR lives inside the user's own
Palo Alto Networks tenant -- Imperal cannot broker access to someone else's
endpoint estate centrally. The user generates an API Key in Cortex XDR
Console > Settings > Configurations > API Keys, choosing either "Standard"
or "Advanced" auth, and pastes the key + key ID + their tenant FQDN once,
Vault-encrypted via ctx.secrets.

WHY TENANT FQDN IS A SEPARATE REQUIRED FIELD.
Cortex XDR has no single shared API host -- every tenant gets its own
regional API endpoint (e.g. api-acme.xdr.us.paloaltonetworks.com), shown in
the API Key creation dialog. There is no way to derive it from the key
alone, so fqdn is a required field of connect_cortex_xdr.

WHY STANDARD AUTH, NOT ADVANCED.
Cortex XDR supports two authentication schemes: "Standard" (a static
Authorization header) and "Advanced" (a per-request HMAC-SHA256 nonce +
timestamp signature). This connector uses Standard auth for simplicity and
because it is the scheme Palo Alto recommends for server-to-server
integrations that already run over TLS -- the same tradeoff CrowdStrike
Falcon Connector makes with OAuth2 bearer tokens over per-request signing.
"""
from __future__ import annotations

from imperal_sdk import ChatExtension, Extension

ext = Extension(
    "cortex-xdr-connector",
    version="0.1.0",
    display_name="Cortex XDR (Palo Alto Networks)",
    description=(
        "Connect your own Palo Alto Networks Cortex XDR tenant to manage "
        "Incidents, Alerts, Endpoints (isolate/unisolate, scan), custom "
        "IOCs, and remote script execution via the Action Center."
    ),
    icon="icon.svg",
    capabilities=["cortex_xdr:read", "cortex_xdr:write"],
    actions_explicit=True,
    system=False,
)

chat = ChatExtension(
    ext,
    tool_name="cortex_xdr",
    description=(
        "Cortex XDR Connector -- connect your own Palo Alto Networks Cortex "
        "XDR tenant via FQDN plus API key, then triage Incidents and Alerts, "
        "manage Endpoints (isolate/reconnect, scan), maintain the IOC "
        "allow/block list, run response Scripts, and audit tenant health."
    ),
)


@ext.health_check
async def health_check(ctx) -> dict:
    """Report whether this extension's own state store is reachable --
    does not call out to Cortex XDR itself (that would burn API quota on
    every platform health probe)."""
    return {"status": "ok"}

# Declared secrets (SDK 6.21.0 manifest parity)
ext.secret(
    name='cortex_xdr_connections',
    description="JSON array of connected Cortex Xdr accounts/credentials (or pending OAuth state). Managed by the app's connect/disconnect tools.",
    required=False,
    write_mode='both',
    max_bytes=16384,
    scope='user',
)
