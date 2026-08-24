"""Cortex XDR HTTP client -- Standard auth (static Authorization header +
x-xdr-auth-id), per-tenant FQDN. Uses the platform's own `ctx.http` (async),
never `requests`. Same ClientFail/fail() shape as sentinel_client.py.
"""
from __future__ import annotations


class ClientFail(Exception):
    def __init__(self, message: str, status: int = 0):
        super().__init__(message)
        self.message = message
        self.status = status

    def __str__(self) -> str:
        return self.message


def fail(message: str, status: int = 0):
    raise ClientFail(message, status)


def _base_url(conn: dict) -> str:
    fqdn = conn.get("fqdn", "").strip().rstrip("/")
    if fqdn.startswith("http://") or fqdn.startswith("https://"):
        return f"{fqdn}/public_api/v1"
    return f"https://{fqdn}/public_api/v1"


def _headers(conn: dict) -> dict:
    return {
        "Authorization": conn.get("api_key", ""),
        "x-xdr-auth-id": str(conn.get("api_key_id", "")),
        "Content-Type": "application/json",
    }


async def api_post(ctx, conn: dict, path: str, request_data: dict | None = None) -> dict:
    url = f"{_base_url(conn)}{path}"
    body = {"request_data": request_data or {}}
    try:
        resp = await ctx.http.request("POST", url, headers=_headers(conn), json=body, timeout=45)
    except Exception as exc:
        fail(f"Request to Cortex XDR failed: {exc}")
        return {}
    if resp.status_code == 401:
        fail("Cortex XDR rejected the credentials (401) -- check the API key and key ID.", 401)
    if resp.status_code == 403:
        fail("Access denied (403) -- this API key's role lacks permission for this action.", 403)
    if resp.status_code == 404:
        fail(f"Not found (404): {resp.text[:300]}", 404)
    if resp.status_code >= 400:
        fail(f"Cortex XDR API error ({resp.status_code}): {resp.text[:300]}", resp.status_code)
    try:
        data = resp.json()
    except Exception:
        fail("Cortex XDR API returned a non-JSON response.")
        return {}
    return data.get("reply", {}) if isinstance(data, dict) else {}


# -- Incidents --------------------------------------------------------------

async def list_incidents(ctx, conn: dict, status: str = "", limit: int = 50) -> dict:
    filters = []
    if status:
        filters.append({"field": "status", "operator": "eq", "value": status})
    req = {"filters": filters, "search_from": 0, "search_to": limit, "sort": {"field": "creation_time", "keyword": "desc"}}
    return await api_post(ctx, conn, "/incidents/get_incidents/", req)


async def get_incident_extra_data(ctx, conn: dict, incident_id: str) -> dict:
    return await api_post(ctx, conn, "/incidents/get_incident_extra_data/", {"incident_id": incident_id})


async def update_incident(ctx, conn: dict, incident_id: str, update_data: dict) -> dict:
    return await api_post(ctx, conn, "/incidents/update_incident/", {"incident_id": incident_id, "update_data": update_data})


# -- Alerts -------------------------------------------------------------------

async def list_alerts(ctx, conn: dict, incident_id: str = "", limit: int = 50) -> dict:
    if incident_id:
        return await get_incident_extra_data(ctx, conn, incident_id)
    req = {"request_data": {"search_from": 0, "search_to": limit, "sort": {"field": "source_insert_ts", "keyword": "desc"}}}
    return await api_post(ctx, conn, "/alerts/get_alerts_multi_events/", req)


# -- Endpoints ------------------------------------------------------------------

async def list_endpoints(ctx, conn: dict, limit: int = 100) -> dict:
    req = {"search_from": 0, "search_to": limit}
    return await api_post(ctx, conn, "/endpoints/get_endpoints/", req)


async def isolate_endpoint(ctx, conn: dict, endpoint_id: str) -> dict:
    return await api_post(ctx, conn, "/endpoints/isolate/", {"endpoint_id": endpoint_id})


async def unisolate_endpoint(ctx, conn: dict, endpoint_id: str) -> dict:
    return await api_post(ctx, conn, "/endpoints/unisolate/", {"endpoint_id": endpoint_id})


async def scan_endpoint(ctx, conn: dict, endpoint_id_list: list[str]) -> dict:
    return await api_post(ctx, conn, "/endpoints/scan/", {"endpoint_id_list": endpoint_id_list})


# -- IOCs -----------------------------------------------------------------------

async def list_iocs(ctx, conn: dict, limit: int = 100) -> dict:
    req = {"request_data": {"search_from": 0, "search_to": limit}}
    return await api_post(ctx, conn, "/indicators/get_all_iocs/", req)


async def insert_ioc(ctx, conn: dict, indicator: str, ioc_type: str, severity: str, comment: str) -> dict:
    req = {"indicator": indicator, "type": ioc_type, "severity": severity, "comment": comment}
    return await api_post(ctx, conn, "/indicators/insert_jsons/", {"indicators": [req]})


async def remove_ioc(ctx, conn: dict, indicator: str) -> dict:
    return await api_post(ctx, conn, "/indicators/remove_jsons/", {"indicators": [indicator]})


# -- Scripts / Action Center --------------------------------------------------

async def list_scripts(ctx, conn: dict) -> dict:
    return await api_post(ctx, conn, "/scripts/get_script_metadata_list/", {})


async def run_script(ctx, conn: dict, script_uid: str, endpoint_ids: list[str], timeout: int, parameters: dict) -> dict:
    req = {
        "script_uid": script_uid,
        "endpoint_ids": endpoint_ids,
        "timeout": timeout,
        "parameters_values": parameters,
    }
    return await api_post(ctx, conn, "/scripts/run_script/", req)


async def get_script_run_results(ctx, conn: dict, action_id: str) -> dict:
    return await api_post(ctx, conn, "/scripts/get_script_execution_results/", {"action_id": action_id})
