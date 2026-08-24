"""Scripts / Action Center -- run pre-approved remote scripts against
endpoints and read back their execution results. Destructive-adjacent
(runs arbitrary approved script content on a live host), so kept as its
own module per the "explicit, narrow tools" convention.
"""
from __future__ import annotations

import json

from imperal_sdk import ActionResult

import cortex_client as cc
from app import chat
from handlers_connection import _resolve_connection
from schemas import (
    ListScriptsParams, CortexScript, ScriptList,
    RunScriptParams, ActionResultRef,
    GetScriptRunResultsParams, ScriptRunResult, ScriptRunResultList,
)


def _no_conn() -> ActionResult:
    return ActionResult.error("No Cortex XDR tenant is connected yet.")


@chat.function(
    "list_scripts",
    "List scripts available in the connected Cortex XDR tenant's Action Center library.",
    action_type="read", chain_callable=True, data_model=ScriptList,
    event="cortex-xdr-connector.list_scripts",
)
async def list_scripts(ctx, params: ListScriptsParams) -> ActionResult:
    """List scripts available in the Action Center library."""
    conn = await _resolve_connection(ctx, params.connection_id)
    if not conn:
        return _no_conn()
    try:
        body = await cc.list_scripts(ctx, conn)
    except cc.ClientFail as exc:
        return ActionResult.error(str(exc), retryable=(exc.status in (0, 429, 500, 502, 503)))
    items = (body.get("scripts", []) or []) if isinstance(body, dict) else []
    out = ScriptList(items=[
        CortexScript(
            script_uid=d.get("script_uid", ""), name=d.get("name", ""),
            description=d.get("description", "") or "", script_type=d.get("script_type", ""),
        ) for d in items
    ])
    return ActionResult.success(data=out, summary=f"Found {len(out.items)} script(s).")


@chat.function(
    "run_script",
    "Run an approved Action Center script against one or more endpoints -- executes real code on live hosts, use with care.",
    action_type="write", chain_callable=True, data_model=ActionResultRef,
    event="cortex-xdr-connector.run_script", effects=["cortex_xdr.script.executed"],
)
async def run_script(ctx, params: RunScriptParams) -> ActionResult:
    """Run an approved script against one or more endpoints."""
    conn = await _resolve_connection(ctx, params.connection_id)
    if not conn:
        return _no_conn()
    try:
        parameters = json.loads(params.parameters_json) if params.parameters_json else {}
    except (TypeError, ValueError):
        return ActionResult.error("parameters_json is not valid JSON.")
    try:
        body = await cc.run_script(ctx, conn, params.script_uid, params.endpoint_ids, params.timeout, parameters)
    except cc.ClientFail as exc:
        return ActionResult.error(str(exc), retryable=(exc.status in (0, 429, 500, 502, 503)))
    action_id = str(body.get("action_id", "")) if isinstance(body, dict) else ""
    return ActionResult.success(
        data=ActionResultRef(action_id=action_id, status="pending"),
        summary=f"Script queued on {len(params.endpoint_ids)} endpoint(s), action_id={action_id}.",
    )


@chat.function(
    "get_script_run_results",
    "Read the per-endpoint results of a previously run Action Center script by its action_id.",
    action_type="read", chain_callable=True, data_model=ScriptRunResultList,
    event="cortex-xdr-connector.get_script_run_results",
)
async def get_script_run_results(ctx, params: GetScriptRunResultsParams) -> ActionResult:
    """Read the per-endpoint results of a script run."""
    conn = await _resolve_connection(ctx, params.connection_id)
    if not conn:
        return _no_conn()
    try:
        body = await cc.get_script_run_results(ctx, conn, params.action_id)
    except cc.ClientFail as exc:
        return ActionResult.error(str(exc), retryable=(exc.status in (0, 429, 500, 502, 503)))
    results = (body.get("results", []) or []) if isinstance(body, dict) else []
    out = ScriptRunResultList(items=[
        ScriptRunResult(
            endpoint_id=d.get("endpoint_id", ""), status=d.get("status", ""),
            exit_code=int(d.get("exit_code", 0) or 0),
            stdout=d.get("standard_output", "") or "", stderr=d.get("retrieved_files", "") or "",
        ) for d in results
    ])
    return ActionResult.success(data=out, summary=f"{len(out.items)} result(s) for action {params.action_id}.")
