"""Endpoints -- the core EDR surface: list endpoint fleet state, isolate/
unisolate a host from the network, and trigger an on-demand scan.
"""
from __future__ import annotations

import cortex_client as cc
from imperal_sdk import ActionResult

from app import ext, chat
from handlers_connection import _resolve_connection
from schemas import (
    ListEndpointsParams, CortexEndpoint, EndpointList,
    IsolateEndpointParams, ScanEndpointParams,
)


def _no_conn() -> ActionResult:
    return ActionResult.error("No Cortex XDR tenant is connected yet.")


def _to_endpoint(d: dict) -> CortexEndpoint:
    return CortexEndpoint(
        endpoint_id=d.get("endpoint_id", ""),
        endpoint_name=d.get("endpoint_name", "") or d.get("host_name", ""),
        endpoint_status=d.get("endpoint_status", ""),
        ip=", ".join(d.get("ip", []) or []) if isinstance(d.get("ip"), list) else str(d.get("ip", "")),
        os_type=d.get("os_type", ""),
        isolation_status=d.get("is_isolated", "") if isinstance(d.get("is_isolated"), str) else ("isolated" if d.get("is_isolated") else "unisolated"),
        last_seen=str(d.get("last_seen", "")),
    )


@chat.function("list_endpoints", "List endpoints (hosts) enrolled in the connected Cortex XDR tenant.", action_type="read", chain_callable=True, data_model=EndpointList, event="cortex-xdr-connector.list_endpoints")
async def list_endpoints(ctx, params: ListEndpointsParams) -> ActionResult:
    """List endpoints enrolled in the connected Cortex XDR tenant."""
    conn = await _resolve_connection(ctx, params.connection_id)
    if not conn:
        return _no_conn()
    try:
        body = await cc.list_endpoints(ctx, conn, limit=params.limit)
    except cc.ClientFail as exc:
        return ActionResult.error(str(exc), retryable=(exc.status in (0, 429, 500, 502, 503)))
    items = (body.get("endpoints", []) or []) if isinstance(body, dict) else []
    out = EndpointList(items=[_to_endpoint(d) for d in items])
    return ActionResult.success(data=out, summary=f"Found {len(out.items)} endpoint(s).")


@chat.function("isolate_endpoint", "Isolate an endpoint from the network -- cuts almost all network access immediately except the Cortex XDR agent channel. Use only for active threat containment.", action_type="write", chain_callable=True, data_model=CortexEndpoint, event="cortex-xdr-connector.isolate_endpoint", effects=["cortex_xdr.endpoint.isolated"])
async def isolate_endpoint(ctx, params: IsolateEndpointParams) -> ActionResult:
    """Isolate an endpoint from the network."""
    conn = await _resolve_connection(ctx, params.connection_id)
    if not conn:
        return _no_conn()
    try:
        await cc.isolate_endpoint(ctx, conn, params.endpoint_id)
    except cc.ClientFail as exc:
        return ActionResult.error(str(exc), retryable=(exc.status in (0, 429, 500, 502, 503)))
    return ActionResult.success(data=CortexEndpoint(endpoint_id=params.endpoint_id, isolation_status="isolated"), summary=f"Isolated endpoint {params.endpoint_id}.")


@chat.function("unisolate_endpoint", "Restore an isolated endpoint's normal network access.", action_type="write", chain_callable=True, data_model=CortexEndpoint, event="cortex-xdr-connector.unisolate_endpoint", effects=["cortex_xdr.endpoint.unisolated"])
async def unisolate_endpoint(ctx, params: IsolateEndpointParams) -> ActionResult:
    """Restore an isolated endpoint's normal network access."""
    conn = await _resolve_connection(ctx, params.connection_id)
    if not conn:
        return _no_conn()
    try:
        await cc.unisolate_endpoint(ctx, conn, params.endpoint_id)
    except cc.ClientFail as exc:
        return ActionResult.error(str(exc), retryable=(exc.status in (0, 429, 500, 502, 503)))
    return ActionResult.success(data=CortexEndpoint(endpoint_id=params.endpoint_id, isolation_status="unisolated"), summary=f"Unisolated endpoint {params.endpoint_id}.")


@chat.function("scan_endpoint", "Trigger an on-demand malware scan on one or more endpoints.", action_type="write", chain_callable=True, data_model=CortexEndpoint, event="cortex-xdr-connector.scan_endpoint", effects=["cortex_xdr.endpoint.scan_triggered"])
async def scan_endpoint(ctx, params: ScanEndpointParams) -> ActionResult:
    """Trigger an on-demand scan on one or more endpoints."""
    conn = await _resolve_connection(ctx, params.connection_id)
    if not conn:
        return _no_conn()
    try:
        await cc.scan_endpoint(ctx, conn, params.endpoint_ids)
    except cc.ClientFail as exc:
        return ActionResult.error(str(exc), retryable=(exc.status in (0, 429, 500, 502, 503)))
    return ActionResult.success(data=CortexEndpoint(endpoint_id=", ".join(params.endpoint_ids)), summary=f"Scan triggered on {len(params.endpoint_ids)} endpoint(s).")
