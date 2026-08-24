"""IOCs (Custom Indicators) -- fleet-wide detection rules for hashes, IPs,
domains, and paths, same pattern as CrowdStrike/Defender/Sentinel indicator
management in this portfolio.
"""
from __future__ import annotations

import cortex_client as cc
from imperal_sdk import ActionResult

from app import ext, chat
from handlers_connection import _resolve_connection
from schemas import (
    ListIocsParams, CortexIoc, IocList, CreateIocParams, RemoveIocParams, DeleteResult,
)


def _no_conn() -> ActionResult:
    return ActionResult.error("No Cortex XDR tenant is connected yet.")


def _to_ioc(d: dict) -> CortexIoc:
    return CortexIoc(
        indicator=d.get("indicator", "") or d.get("value", ""),
        ioc_type=d.get("type", ""),
        severity=d.get("severity", ""),
        reputation=d.get("reputation", ""),
        comment=d.get("comment", "") or "",
        expiration_date=str(d.get("expiration_date", "")),
    )


@chat.function("list_iocs", "List custom Indicators (IOCs) configured on the connected Cortex XDR tenant.", action_type="read", chain_callable=True, data_model=IocList, event="cortex-xdr-connector.list_iocs")
async def list_iocs(ctx, params: ListIocsParams) -> ActionResult:
    """List custom Indicators (IOCs) on the connected Cortex XDR tenant."""
    conn = await _resolve_connection(ctx, params.connection_id)
    if not conn:
        return _no_conn()
    try:
        body = await cc.list_iocs(ctx, conn, limit=params.limit)
    except cc.ClientFail as exc:
        return ActionResult.error(str(exc), retryable=(exc.status in (0, 429, 500, 502, 503)))
    items = (body.get("iocs", []) or body.get("data", []) or []) if isinstance(body, dict) else []
    out = IocList(items=[_to_ioc(d) for d in items])
    return ActionResult.success(data=out, summary=f"Found {len(out.items)} indicator(s).")


@chat.function("create_ioc", "Create a custom Indicator (IOC) on the connected Cortex XDR tenant to flag or block a hash, IP, domain, or path fleet-wide.", action_type="write", chain_callable=True, data_model=CortexIoc, event="cortex-xdr-connector.create_ioc", effects=["cortex_xdr.ioc.created"])
async def create_ioc(ctx, params: CreateIocParams) -> ActionResult:
    """Create a custom Indicator (IOC) on the connected Cortex XDR tenant."""
    conn = await _resolve_connection(ctx, params.connection_id)
    if not conn:
        return _no_conn()
    try:
        await cc.insert_ioc(ctx, conn, params.indicator, params.ioc_type, params.severity, params.comment)
    except cc.ClientFail as exc:
        return ActionResult.error(str(exc), retryable=(exc.status in (0, 429, 500, 502, 503)))
    return ActionResult.success(data=CortexIoc(indicator=params.indicator, ioc_type=params.ioc_type, severity=params.severity, comment=params.comment), summary=f"Created indicator {params.indicator}.")


@chat.function("remove_ioc", "Remove a custom Indicator (IOC) from the connected Cortex XDR tenant.", action_type="write", chain_callable=True, data_model=DeleteResult, event="cortex-xdr-connector.remove_ioc", effects=["cortex_xdr.ioc.deleted"])
async def remove_ioc(ctx, params: RemoveIocParams) -> ActionResult:
    """Remove a custom Indicator (IOC)."""
    conn = await _resolve_connection(ctx, params.connection_id)
    if not conn:
        return _no_conn()
    try:
        await cc.remove_ioc(ctx, conn, params.indicator)
    except cc.ClientFail as exc:
        return ActionResult.error(str(exc), retryable=(exc.status in (0, 429, 500, 502, 503)))
    return ActionResult.success(data=DeleteResult(deleted=True), summary=f"Removed indicator {params.indicator}.")
