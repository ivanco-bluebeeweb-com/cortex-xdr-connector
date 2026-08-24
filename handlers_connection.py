"""Connection management: connect/disconnect Cortex XDR tenants. Validates
credentials with a real get_incidents call before saving (IDEAL_ONBOARDING.md
step 2) so a bad key/key_id/fqdn is caught at connect time.
"""
from __future__ import annotations

import json
import uuid

from imperal_sdk import ActionResult

import cortex_client as cc
from app import ext, chat
from schemas import (
    NoParams, ConnectCortexXdrParams, ProviderConnection, ProviderConnectionList,
    DisconnectCortexXdrParams, DeleteResult,
)

_CONN_SECRET = "cortex_xdr_connections"


async def _load_connections(ctx) -> list[dict]:
    raw = await ctx.secrets.get(_CONN_SECRET)
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        return []
    return data if isinstance(data, list) else []


async def _save_connections(ctx, items: list[dict]) -> None:
    await ctx.secrets.set(_CONN_SECRET, json.dumps(items))


async def _resolve_connection(ctx, connection_id: str = "") -> dict | None:
    conns = await _load_connections(ctx)
    if not conns:
        return None
    if connection_id:
        for c in conns:
            if c.get("id") == connection_id:
                return c
        return None
    return conns[0]


def _to_conn_entity(c: dict) -> ProviderConnection:
    return ProviderConnection(
        id=c.get("id", ""),
        title=c.get("label") or c.get("fqdn", ""),
        connected=True,
        detail=c.get("fqdn", ""),
        fqdn=c.get("fqdn", ""),
    )


@chat.function("connect_cortex_xdr", "Connect your own Palo Alto Networks Cortex XDR tenant (Standard API key + key ID + tenant FQDN), verifying the credentials with a real call before saving.", action_type="write", chain_callable=True, data_model=ProviderConnection, event="cortex-xdr-connector.connect_cortex_xdr", effects=["cortex_xdr.connection.created"])
async def connect_cortex_xdr(ctx, params: ConnectCortexXdrParams) -> ActionResult:
    """Connect a Cortex XDR tenant, verifying credentials with a real API call first."""
    conn = {
        "id": uuid.uuid4().hex,
        "label": params.label,
        "fqdn": params.fqdn.strip(),
        "api_key_id": params.api_key_id.strip(),
        "api_key": params.api_key.strip(),
    }
    try:
        await cc.list_incidents(ctx, conn, limit=1)
    except cc.ClientFail as exc:
        return ActionResult.error(f"Could not verify Cortex XDR credentials: {exc}", retryable=(exc.status in (0, 429, 500, 502, 503)))
    conns = await _load_connections(ctx)
    conns.append(conn)
    await _save_connections(ctx, conns)
    return ActionResult.success(data=_to_conn_entity(conn), summary=f"Connected Cortex XDR tenant {conn['fqdn']}.")


@chat.function("list_connections", "List connected Cortex XDR tenants.", action_type="read", chain_callable=True, data_model=ProviderConnectionList, event="cortex-xdr-connector.list_connections")
async def list_connections(ctx, params: NoParams) -> ActionResult:
    """List connected Cortex XDR tenants."""
    conns = await _load_connections(ctx)
    return ActionResult.success(data=ProviderConnectionList(items=[_to_conn_entity(c) for c in conns]), summary=f"{len(conns)} connected tenant(s).")


@chat.function("disconnect_cortex_xdr", "Disconnect a Cortex XDR tenant, removing its stored API key.", action_type="write", chain_callable=True, data_model=DeleteResult, event="cortex-xdr-connector.disconnect_cortex_xdr", effects=["cortex_xdr.connection.deleted"])
async def disconnect_cortex_xdr(ctx, params: DisconnectCortexXdrParams) -> ActionResult:
    """Disconnect a Cortex XDR tenant."""
    conns = await _load_connections(ctx)
    remaining = [c for c in conns if c.get("id") != params.connection_id]
    if len(remaining) == len(conns):
        return ActionResult.error("Connection not found.")
    await _save_connections(ctx, remaining)
    return ActionResult.success(data=DeleteResult(deleted=True), summary="Disconnected Cortex XDR tenant.")
