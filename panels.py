"""Cortex XDR Connector panels -- left sidebar, no cards, per
UI_INTERFACE_STANDARD.md convention (same as CrowdStrike/Defender/Sentinel).
Every input carries its own label with a contextually specific placeholder;
the connect form is stretched to the full sidebar width; the "Where do I get
an API key?" instructions live ONLY in the help overlay, not duplicated in
the sidebar text.
"""
from __future__ import annotations

from imperal_sdk import ui

from app import ext
from handlers_connection import _load_connections


def _settings_button() -> ui.UINode:
    return ui.Button(
        "App settings", variant="secondary", size="sm", full_width=True,
        icon="Settings", on_click=ui.Call("__panel__cortex_settings"),
    )


@ext.panel("cortex_sidebar", slot="left", title="Cortex XDR")
async def cortex_sidebar(ctx, **kwargs) -> ui.UINode:
    connections = await _load_connections(ctx)
    if not connections:
        return ui.Stack(direction="v", gap=3, align="stretch", children=[
            ui.Button("Где взять API key?", variant="ghost", size="sm", icon="HelpCircle",
                      on_click=ui.Call("__panel__cortex_connect_help")),
            ui.Form(action="connect_cortex_xdr", submit_label="Подключить тенант", children=[
                ui.Stack(direction="v", gap=1, align="stretch", children=[
                    ui.Text("Название (опционально)", variant="label"),
                    ui.Input(param_name="label", placeholder="Acme SOC Tenant"),
                ]),
                ui.Stack(direction="v", gap=1, align="stretch", children=[
                    ui.Text("Tenant FQDN", variant="label"),
                    ui.Input(param_name="fqdn", placeholder="api-acme.xdr.us.paloaltonetworks.com"),
                ]),
                ui.Stack(direction="v", gap=1, align="stretch", children=[
                    ui.Text("API Key ID", variant="label"),
                    ui.Input(param_name="api_key_id", placeholder="12"),
                ]),
                ui.Stack(direction="v", gap=1, align="stretch", children=[
                    ui.Text("API Key", variant="label"),
                    ui.Password(param_name="api_key", placeholder="Значение API-ключа"),
                ]),
            ]),
        ])
    conn = connections[0]
    return ui.Stack(direction="v", gap=3, align="stretch", children=[
        ui.Text(conn.get("label") or conn.get("fqdn", ""), variant="subtitle"),
        ui.Divider(),
        ui.ListItem(id="cortex_incidents", title="Incidents", icon="AlertTriangle", on_click=ui.Call("__panel__cortex_incidents")),
        ui.ListItem(id="cortex_alerts", title="Alerts", icon="Bell", on_click=ui.Call("__panel__cortex_alerts")),
        ui.ListItem(id="cortex_endpoints", title="Endpoints", icon="Monitor", on_click=ui.Call("__panel__cortex_endpoints")),
        ui.ListItem(id="cortex_iocs", title="IOCs", icon="Fingerprint", on_click=ui.Call("__panel__cortex_iocs")),
        ui.ListItem(id="cortex_audit", title="Health audit", icon="ShieldCheck", on_click=ui.Call("__panel__cortex_audit")),
        ui.Divider(),
        _settings_button(),
    ])


@ext.panel("cortex_connect_help", slot="overlay", title="Где взять API key Cortex XDR?")
async def cortex_connect_help(ctx, **kwargs) -> ui.UINode:
    return ui.Markdown(
        "**Cortex XDR Console** → Settings → Configurations → API Keys → "
        "New Key. Выберите тип **Standard**. FQDN тенанта (например "
        "`api-acme.xdr.us.paloaltonetworks.com`) показан в том же диалоге "
        "создания ключа — он у каждого тенанта свой, взять его больше "
        "неоткуда."
    )
