"""One-call estate health audit -- open incidents by severity, unassigned
High/Critical incidents, and disconnected endpoints, the same value-add
pattern as audit_tenant/audit_estate in every other connector this span.
"""
from __future__ import annotations

import cortex_client as cc
from imperal_sdk import ActionResult

from app import ext, chat
from handlers_connection import _resolve_connection
from schemas import AuditCortexTenantParams, AuditReport, AuditFinding


def _no_conn() -> ActionResult:
    return ActionResult.error("No Cortex XDR tenant is connected yet.")


@chat.function("audit_cortex_tenant", "Build one aggregated health report across the connected Cortex XDR tenant: open incidents by severity, unassigned High/Critical incidents, and disconnected endpoints.", action_type="read", chain_callable=True, data_model=AuditReport, event="cortex-xdr-connector.audit_cortex_tenant")
async def audit_cortex_tenant(ctx, params: AuditCortexTenantParams) -> ActionResult:
    """Build one aggregated health report across the connected Cortex XDR tenant."""
    conn = await _resolve_connection(ctx, params.connection_id)
    if not conn:
        return _no_conn()
    findings: list[AuditFinding] = []
    try:
        inc_body = await cc.list_incidents(ctx, conn, status="", limit=100)
    except cc.ClientFail as exc:
        return ActionResult.error(str(exc), retryable=(exc.status in (0, 429, 500, 502, 503)))
    incidents = (inc_body.get("incidents", []) or []) if isinstance(inc_body, dict) else []
    open_incidents = [i for i in incidents if i.get("status") not in ("resolved_threat_handled", "resolved_known_issue", "resolved_duplicate", "resolved_false_positive", "resolved_other", "resolved_auto")]
    unassigned_hc = [i for i in open_incidents if i.get("severity") in ("high", "critical") and not i.get("assigned_user_mail")]
    for i in unassigned_hc:
        findings.append(AuditFinding(
            kind="unassigned_incident",
            detail=f"Incident {i.get('incident_id', '')} ({i.get('severity', '')}) has no assigned owner.",
            severity=i.get("severity", ""),
        ))
    try:
        ep_body = await cc.list_endpoints(ctx, conn, limit=200)
    except cc.ClientFail as exc:
        return ActionResult.error(str(exc), retryable=(exc.status in (0, 429, 500, 502, 503)))
    endpoints = (ep_body.get("endpoints", []) or []) if isinstance(ep_body, dict) else []
    disconnected = [e for e in endpoints if (e.get("endpoint_status", "") or "").lower() not in ("connected", "connected_via_transparent_proxy")]
    for e in disconnected[:20]:
        findings.append(AuditFinding(
            kind="disconnected_endpoint",
            detail=f"Endpoint {e.get('endpoint_name', e.get('endpoint_id', ''))} status: {e.get('endpoint_status', '')}.",
            severity="medium",
        ))
    out = AuditReport(
        connection_id=conn.get("id", ""),
        open_incidents=len(open_incidents),
        unassigned_high_critical=len(unassigned_hc),
        disconnected_endpoints=len(disconnected),
        findings=findings,
    )
    return ActionResult.success(data=out, summary=f"{out.open_incidents} open incident(s), {out.unassigned_high_critical} unassigned High/Critical, {out.disconnected_endpoints} disconnected endpoint(s).")
