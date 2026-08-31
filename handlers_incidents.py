"""Incidents and Alerts -- Cortex XDR's SOC triage queue. Resolving an
incident (status starting with 'resolved') requires resolve_comment per
Cortex XDR's own API constraint.
"""
from __future__ import annotations

from imperal_sdk import ActionResult

import cortex_client as cc
from app import chat
from handlers_connection import _resolve_connection
from schemas import (
    ListIncidentsParams, CortexIncident, IncidentList,
    GetIncidentParams, UpdateIncidentParams,
    ListAlertsParams, CortexAlert, AlertList,
)


def _to_incident(d: dict) -> CortexIncident:
    return CortexIncident(
        incident_id=str(d.get("incident_id", "")),
        description=d.get("description", "") or "",
        severity=d.get("severity", ""),
        status=d.get("status", ""),
        host_count=int(d.get("host_count", 0) or 0),
        user_count=int(d.get("user_count", 0) or 0),
        alert_count=int(d.get("alert_count", 0) or 0),
        assigned_user=d.get("assigned_user_mail", "") or d.get("assigned_user_pretty_name", "") or "",
        creation_time=str(d.get("creation_time", "")),
        modification_time=str(d.get("modification_time", "")),
    )


@chat.function(
    "list_incidents",
    "List incidents on the connected Cortex XDR tenant, optionally filtered by status.",
    action_type="read", chain_callable=True, data_model=IncidentList,
    event="cortex-xdr-connector.list_incidents",
)
async def list_incidents(ctx, params: ListIncidentsParams) -> ActionResult:
    """List incidents on the connected Cortex XDR tenant."""
    conn = await _resolve_connection(ctx, params.connection_id)
    if conn is None:
        return ActionResult.error("No Cortex XDR tenant connected yet. Use connect_cortex_xdr first.")
    try:
        body = await cc.list_incidents(ctx, conn, status=params.status, limit=params.limit)
    except cc.ClientFail as exc:
        return ActionResult.error(str(exc))
    incidents = (body.get("incidents") or [])
    items = [_to_incident(i) for i in incidents]
    return ActionResult.success(data=IncidentList(items=items), summary=f"{len(items)} incident(s).")


@chat.function(
    "get_incident",
    "Read one Cortex XDR incident in full, including its related alerts.",
    action_type="read", chain_callable=True, data_model=CortexIncident,
    event="cortex-xdr-connector.get_incident",
)
async def get_incident(ctx, params: GetIncidentParams) -> ActionResult:
    """Read one Cortex XDR incident in full."""
    conn = await _resolve_connection(ctx, params.connection_id)
    if conn is None:
        return ActionResult.error("No Cortex XDR tenant connected yet. Use connect_cortex_xdr first.")
    try:
        body = await cc.get_incident_extra_data(ctx, conn, params.incident_id)
    except cc.ClientFail as exc:
        return ActionResult.error(str(exc))
    incident = body.get("incident") or {}
    if not incident:
        return ActionResult.error(f"Incident '{params.incident_id}' not found.")
    return ActionResult.success(data=_to_incident(incident), summary="Incident retrieved.")


@chat.function(
    "update_incident",
    "Update an existing Cortex XDR incident's status, assignee, or severity. A resolve_comment is required when status starts with 'resolved'.",
    action_type="write", chain_callable=True, data_model=CortexIncident,
    event="cortex-xdr-connector.update_incident", effects=["cortex_xdr.incident.updated"],
)
async def update_incident(ctx, params: UpdateIncidentParams) -> ActionResult:
    """Update a Cortex XDR incident's status, assignee, or severity."""
    conn = await _resolve_connection(ctx, params.connection_id)
    if conn is None:
        return ActionResult.error("No Cortex XDR tenant connected yet. Use connect_cortex_xdr first.")
    if params.status.startswith("resolved") and not params.resolve_comment:
        return ActionResult.error(
            "Cortex XDR requires resolve_comment when setting a 'resolved_*' status -- "
            "explain why the incident is being closed."
        )
    update_data: dict = {}
    if params.status:
        update_data["status"] = params.status
    if params.assigned_user_mail:
        update_data["assigned_user_mail"] = params.assigned_user_mail
    if params.manual_severity:
        update_data["manual_severity"] = params.manual_severity
    if params.resolve_comment:
        update_data["resolve_comment"] = params.resolve_comment
    if not update_data:
        return ActionResult.error("Nothing to update -- provide at least one field.")
    try:
        await cc.update_incident(ctx, conn, params.incident_id, update_data)
        body = await cc.get_incident_extra_data(ctx, conn, params.incident_id)
    except cc.ClientFail as exc:
        return ActionResult.error(str(exc))
    incident = body.get("incident") or {}
    return ActionResult.success(data=_to_incident(incident), summary=f"Updated incident {params.incident_id}.")


@chat.function(
    "list_alerts",
    "List alerts on the connected Cortex XDR tenant, optionally restricted to one incident.",
    action_type="read", chain_callable=True, data_model=AlertList,
    event="cortex-xdr-connector.list_alerts",
)
async def list_alerts(ctx, params: ListAlertsParams) -> ActionResult:
    """List alerts, optionally restricted to one incident."""
    conn = await _resolve_connection(ctx, params.connection_id)
    if conn is None:
        return ActionResult.error("No Cortex XDR tenant connected yet. Use connect_cortex_xdr first.")
    try:
        body = await cc.list_alerts(ctx, conn, incident_id=params.incident_id, limit=params.limit)
    except cc.ClientFail as exc:
        return ActionResult.error(str(exc))
    if params.incident_id:
        raw_alerts = (body.get("incident", {}) or {}).get("alerts", {}).get("data", []) or []
    else:
        raw_alerts = body.get("alerts", []) or []
    items = []
    for a in raw_alerts:
        items.append(CortexAlert(
            alert_id=str(a.get("alert_id", a.get("internal_id", ""))),
            name=a.get("name", "") or a.get("alert_name", ""),
            severity=a.get("severity", ""),
            category=a.get("category", "") or a.get("alert_category", ""),
            host_name=a.get("host_name", "") or a.get("endpoint_name", ""),
            action=a.get("action", "") or a.get("action_pretty", ""),
            detection_timestamp=str(a.get("detection_timestamp", "") or a.get("source_insert_ts", "")),
        ))
    return ActionResult.success(data=AlertList(items=items), summary=f"{len(items)} alert(s).")
