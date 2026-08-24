"""Cortex XDR Connector -- center panels for Incidents, Alerts, Endpoints,
IOCs, and the tenant health audit, per UI_COMPONENT_PLAN.md.
"""
from __future__ import annotations

from imperal_sdk import ui

from app import ext
from handlers_connection import _load_connections
import cortex_client as cc


def _sev_badge(sev: str) -> ui.UINode:
    s = (sev or "").lower()
    variant = "error" if s in ("high", "critical") else ("warning" if s == "medium" else "default")
    return ui.Badge(text=sev or "unknown", variant=variant)


@ext.panel("cortex_center", slot="center")
async def cortex_center(ctx, **kwargs) -> ui.UINode:
    """Base (non-overlay) center panel -- rendered before any sidebar item is
    clicked, per UI_INTERFACE_STANDARD.md's mandatory base-center-panel rule."""
    connections = await _load_connections(ctx)
    if not connections:
        return ui.Empty(
            message="Connect your Cortex XDR tenant first.",
            icon="Shield",
        )
    return ui.Stack(direction="v", gap=3, align="stretch", children=[
        ui.Text("Cortex XDR", variant="heading"),
        ui.Text(
            "Ask Webbee to list incidents, alerts, endpoints, IOCs, run a script, or run a tenant health audit.",
            variant="caption",
        ),
    ])


@ext.panel("cortex_incidents", slot="center", title="Incidents", center_overlay=True)
async def cortex_incidents(ctx, **kwargs) -> ui.UINode:
    connections = await _load_connections(ctx)
    if not connections:
        return ui.Empty(message="Nothing to show here", icon="AlertTriangle")
    conn = connections[0]
    try:
        body = await cc.list_incidents(ctx, conn, status="", limit=100)
    except cc.ClientFail as e:
        return ui.Alert(type="error", message=str(e))
    items = (body.get("incidents", []) or []) if isinstance(body, dict) else []
    if not items:
        return ui.Empty(message="No incidents found", icon="AlertTriangle")
    rows = [{
        "id": str(i.get("incident_id", "")),
        "description": i.get("description", "") or "",
        "severity": i.get("severity", ""),
        "status": i.get("status", ""),
        "assigned": i.get("assigned_user_mail", "") or "—",
    } for i in items]
    return ui.Stack(direction="v", gap=3, children=[
        ui.Header(text="Incidents", level=2),
        ui.DataTable(
            columns=[
                {"key": "id", "label": "#"},
                {"key": "description", "label": "Description"},
                {"key": "severity", "label": "Severity"},
                {"key": "status", "label": "Status"},
                {"key": "assigned", "label": "Assigned to"},
            ],
            rows=rows,
        ),
    ])


@ext.panel("cortex_alerts", slot="center", title="Alerts", center_overlay=True)
async def cortex_alerts(ctx, **kwargs) -> ui.UINode:
    connections = await _load_connections(ctx)
    if not connections:
        return ui.Empty(message="Nothing to show here", icon="Bell")
    conn = connections[0]
    try:
        body = await cc.list_alerts(ctx, conn, incident_id="", limit=100)
    except cc.ClientFail as e:
        return ui.Alert(type="error", message=str(e))
    items = (body.get("alerts", []) or []) if isinstance(body, dict) else []
    if not items:
        return ui.Empty(message="No alerts found", icon="Bell")
    rows = [{
        "name": a.get("name", ""), "severity": a.get("severity", ""),
        "category": a.get("category", ""), "host": a.get("host_name", "") or "—",
        "time": str(a.get("detection_timestamp", "")),
    } for a in items]
    return ui.Stack(direction="v", gap=3, children=[
        ui.Header(text="Alerts", level=2),
        ui.DataTable(columns=[
            {"key": "name", "label": "Alert"}, {"key": "severity", "label": "Severity"},
            {"key": "category", "label": "Category"}, {"key": "host", "label": "Host"},
            {"key": "time", "label": "Detected"},
        ], rows=rows),
    ])


@ext.panel("cortex_endpoints", slot="center", title="Endpoints", center_overlay=True)
async def cortex_endpoints(ctx, **kwargs) -> ui.UINode:
    connections = await _load_connections(ctx)
    if not connections:
        return ui.Empty(message="Nothing to show here", icon="Monitor")
    conn = connections[0]
    try:
        body = await cc.list_endpoints(ctx, conn, status="", limit=100)
    except cc.ClientFail as e:
        return ui.Alert(type="error", message=str(e))
    items = (body.get("endpoints", []) or []) if isinstance(body, dict) else []
    if not items:
        return ui.Empty(message="No endpoints found", icon="Monitor")
    rows = [{
        "name": e.get("endpoint_name", "") or e.get("host_name", "") or "—",
        "status": e.get("endpoint_status", ""), "os": e.get("os_type", ""),
        "isolated": "Yes" if e.get("is_isolated") else "No",
        "last_seen": str(e.get("last_seen", "")),
    } for e in items]
    return ui.Stack(direction="v", gap=3, children=[
        ui.Header(text="Endpoints", level=2),
        ui.DataTable(columns=[
            {"key": "name", "label": "Name"}, {"key": "status", "label": "Status"},
            {"key": "os", "label": "OS"}, {"key": "isolated", "label": "Isolated"},
            {"key": "last_seen", "label": "Last seen"},
        ], rows=rows),
    ])


@ext.panel("cortex_iocs", slot="center", title="IOCs", center_overlay=True)
async def cortex_iocs(ctx, **kwargs) -> ui.UINode:
    connections = await _load_connections(ctx)
    if not connections:
        return ui.Empty(message="Nothing to show here", icon="Fingerprint")
    conn = connections[0]
    try:
        body = await cc.list_iocs(ctx, conn, limit=200)
    except cc.ClientFail as e:
        return ui.Alert(type="error", message=str(e))
    items = (body.get("iocs", []) or []) if isinstance(body, dict) else []
    if not items:
        return ui.Empty(message="No custom indicators found", icon="Fingerprint")
    rows = [{
        "indicator": d.get("indicator", "") or d.get("value", ""),
        "type": d.get("type", ""), "severity": d.get("severity", ""),
        "reputation": d.get("reputation", ""), "expires": str(d.get("expiration_date", "")) or "never",
    } for d in items]
    return ui.Stack(direction="v", gap=3, children=[
        ui.Header(text="Custom Indicators (IOCs)", level=2),
        ui.DataTable(columns=[
            {"key": "indicator", "label": "Indicator"}, {"key": "type", "label": "Type"},
            {"key": "severity", "label": "Severity"}, {"key": "reputation", "label": "Reputation"},
            {"key": "expires", "label": "Expires"},
        ], rows=rows),
    ])


@ext.panel("cortex_audit", slot="center", title="Health audit", center_overlay=True)
async def cortex_audit(ctx, **kwargs) -> ui.UINode:
    connections = await _load_connections(ctx)
    if not connections:
        return ui.Empty(message="Nothing to show here", icon="ShieldCheck")
    conn = connections[0]
    try:
        inc_body = await cc.list_incidents(ctx, conn, status="", limit=100)
        ep_body = await cc.list_endpoints(ctx, conn, status="", limit=100)
    except cc.ClientFail as e:
        return ui.Alert(type="error", message=str(e))
    incidents = (inc_body.get("incidents", []) or []) if isinstance(inc_body, dict) else []
    endpoints = (ep_body.get("endpoints", []) or []) if isinstance(ep_body, dict) else []
    open_incidents = sum(1 for i in incidents if not (i.get("status") or "").lower().startswith("resolved"))
    disconnected = sum(1 for e in endpoints if (e.get("endpoint_status") or "").lower() != "connected")
    return ui.Stack(direction="v", gap=3, children=[
        ui.Header(text="Cortex XDR tenant health", level=2),
        ui.Stat(label="Open incidents", value=str(open_incidents)),
        ui.Stat(label="Disconnected endpoints", value=str(disconnected)),
        ui.Text("Запустите audit_cortex_tenant для полного отчёта с находками.", variant="caption"),
    ])
