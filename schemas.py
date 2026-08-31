"""Pydantic params models + SDL entity contracts for Cortex XDR Connector.
Module-scope (V17 federal invariant). Organized by domain to match
handlers_*.py split (connection, incidents/alerts, endpoints, iocs, scripts).
"""
from __future__ import annotations

from pydantic import BaseModel, Field
from imperal_sdk import sdl


class NoParams(BaseModel):
    """Explicit empty params model -- V17 disallows untyped handlers."""
    pass


# -- Connection -------------------------------------------------------------

class ConnectCortexXdrParams(BaseModel):
    label: str = Field("", description="Optional friendly name for this connection.")
    fqdn: str = Field(..., description="Tenant API FQDN, e.g. api-acme.xdr.us.paloaltonetworks.com.")
    api_key_id: str = Field(..., description="API Key ID shown when the key was created.")
    api_key: str = Field(..., description="The API Key value itself (Standard auth).")


class ProviderConnection(sdl.Entity):
    id: str = ""
    title: str = ""
    connected: bool = False
    detail: str = ""
    fqdn: str = ""


class ProviderConnectionList(sdl.Entity):
    id: str = ""
    title: str = ""
    items: list[ProviderConnection] = []


class DisconnectCortexXdrParams(BaseModel):
    connection_id: str = Field(..., description="Connection id from list_connections.")


class DeleteResult(sdl.Entity):
    id: str = ""
    title: str = ""
    deleted: bool = False


# -- Incidents ----------------------------------------------------------------

class ListIncidentsParams(BaseModel):
    connection_id: str = Field("", description="Connection id; omit to use the only connected tenant.")
    status: str = Field("", description="Filter: new, under_investigation, resolved. Empty = all.")
    limit: int = Field(50, description="Max incidents to return (1-100).")


class CortexIncident(sdl.Entity):
    id: str = ""
    title: str = ""
    incident_id: str = ""
    description: str = ""
    severity: str = ""
    status: str = ""
    host_count: int = 0
    user_count: int = 0
    alert_count: int = 0
    assigned_user: str = ""
    creation_time: str = ""
    modification_time: str = ""


class IncidentList(sdl.Entity):
    id: str = ""
    title: str = ""
    items: list[CortexIncident] = []


class GetIncidentParams(BaseModel):
    connection_id: str = Field("", description="Connection id; omit to use the only connected tenant.")
    incident_id: str = Field(..., description="Incident ID from list_incidents.")


class UpdateIncidentParams(BaseModel):
    connection_id: str = Field("", description="Connection id; omit to use the only connected tenant.")
    incident_id: str = Field(..., description="Incident ID from list_incidents.")
    status: str = Field("", description="New status: new, under_investigation, resolved_threat_handled, resolved_known_issue, resolved_duplicate, resolved_false_positive, resolved_other, resolved_auto. Empty = unchanged.")
    assigned_user_mail: str = Field("", description="Email of the user to assign. Empty = unchanged.")
    manual_severity: str = Field("", description="Override severity: low, medium, high, critical. Empty = unchanged.")
    resolve_comment: str = Field("", description="Comment explaining the resolution -- required by Cortex XDR when status starts with 'resolved'.")


# -- Alerts -------------------------------------------------------------------

class ListAlertsParams(BaseModel):
    connection_id: str = Field("", description="Connection id; omit to use the only connected tenant.")
    incident_id: str = Field("", description="Restrict to alerts inside this incident. Empty = all recent alerts.")
    limit: int = Field(50, description="Max alerts to return (1-100).")


class CortexAlert(sdl.Entity):
    id: str = ""
    title: str = ""
    alert_id: str = ""
    name: str = ""
    severity: str = ""
    category: str = ""
    host_name: str = ""
    action: str = ""
    detection_timestamp: str = ""


class AlertList(sdl.Entity):
    id: str = ""
    title: str = ""
    items: list[CortexAlert] = []


# -- Endpoints ------------------------------------------------------------------

class ListEndpointsParams(BaseModel):
    connection_id: str = Field("", description="Connection id; omit to use the only connected tenant.")
    status: str = Field("", description="Filter: connected, disconnected, lost. Empty = all.")
    limit: int = Field(50, description="Max endpoints to return (1-100).")


class CortexEndpoint(sdl.Entity):
    id: str = ""
    title: str = ""
    endpoint_id: str = ""
    endpoint_name: str = ""
    endpoint_status: str = ""
    ip: str = ""
    os_type: str = ""
    isolation_status: str = ""
    last_seen: str = ""


class EndpointList(sdl.Entity):
    id: str = ""
    title: str = ""
    items: list[CortexEndpoint] = []


class IsolateEndpointParams(BaseModel):
    connection_id: str = Field("", description="Connection id; omit to use the only connected tenant.")
    endpoint_id: str = Field(..., description="Endpoint ID from list_endpoints.")


class ScanEndpointParams(BaseModel):
    connection_id: str = Field("", description="Connection id; omit to use the only connected tenant.")
    endpoint_ids: list[str] = Field(..., description="Endpoint IDs from list_endpoints to scan.")


# -- IOCs -----------------------------------------------------------------------

class ListIocsParams(BaseModel):
    connection_id: str = Field("", description="Connection id; omit to use the only connected tenant.")
    limit: int = Field(50, description="Max indicators to return (1-200).")


class CortexIoc(sdl.Entity):
    id: str = ""
    title: str = ""
    indicator: str = ""
    ioc_type: str = ""
    severity: str = ""
    reputation: str = ""
    expiration_date: str = ""
    comment: str = ""


class IocList(sdl.Entity):
    id: str = ""
    title: str = ""
    items: list[CortexIoc] = []


class CreateIocParams(BaseModel):
    connection_id: str = Field("", description="Connection id; omit to use the only connected tenant.")
    indicator: str = Field(..., description="The indicator value (hash, IP, domain, or filename).")
    ioc_type: str = Field(..., description="Type: HASH, IP, DOMAIN_NAME, or FILENAME.")
    severity: str = Field("MEDIUM", description="Severity: INFO, LOW, MEDIUM, HIGH, CRITICAL.")
    reputation: str = Field("SUSPICIOUS", description="Reputation: GOOD, SUSPICIOUS, BAD, UNKNOWN.")
    comment: str = Field("", description="Optional comment explaining why this indicator was added.")
    expiration_date: str = Field("", description="Optional ISO 8601 expiration date; empty = never expires.")


class RemoveIocParams(BaseModel):
    connection_id: str = Field("", description="Connection id; omit to use the only connected tenant.")
    indicator: str = Field(..., description="The indicator value to remove.")


# -- Scripts / Action Center --------------------------------------------------

class ListScriptsParams(BaseModel):
    connection_id: str = Field("", description="Connection id; omit to use the only connected tenant.")


class CortexScript(sdl.Entity):
    id: str = ""
    title: str = ""
    script_uid: str = ""
    name: str = ""
    description: str = ""
    script_type: str = ""


class ScriptList(sdl.Entity):
    id: str = ""
    title: str = ""
    items: list[CortexScript] = []


class RunScriptParams(BaseModel):
    connection_id: str = Field("", description="Connection id; omit to use the only connected tenant.")
    script_uid: str = Field(..., description="Script UID from list_scripts.")
    endpoint_ids: list[str] = Field(..., description="Endpoint IDs to run the script on.")
    timeout: int = Field(600, description="Timeout in seconds for the script action.")
    parameters_json: str = Field("{}", description="JSON object of script parameters, if the script requires any.")


class ActionResultRef(sdl.Entity):
    id: str = ""
    title: str = ""
    action_id: str = ""
    status: str = ""


class GetScriptRunResultsParams(BaseModel):
    connection_id: str = Field("", description="Connection id; omit to use the only connected tenant.")
    action_id: str = Field(..., description="Action ID returned by run_script.")


class ScriptRunResult(sdl.Entity):
    id: str = ""
    title: str = ""
    endpoint_id: str = ""
    status: str = ""
    exit_code: int = 0
    stdout: str = ""
    stderr: str = ""


class ScriptRunResultList(sdl.Entity):
    id: str = ""
    title: str = ""
    items: list[ScriptRunResult] = []


# -- Audit ----------------------------------------------------------------------

class AuditCortexTenantParams(BaseModel):
    connection_id: str = Field("", description="Connection id; omit to use the only connected tenant.")
    stale_days: int = Field(3, description="Flag open High/Critical incidents unassigned for at least this many days.")


class AuditFinding(sdl.Entity):
    id: str = ""
    title: str = ""
    kind: str = ""
    detail: str = ""
    severity: str = ""


class AuditReport(sdl.Entity):
    id: str = ""
    title: str = ""
    connection_id: str = ""
    open_incidents: int = 0
    unassigned_high_critical: int = 0
    disconnected_endpoints: int = 0
    findings: list[AuditFinding] = []
