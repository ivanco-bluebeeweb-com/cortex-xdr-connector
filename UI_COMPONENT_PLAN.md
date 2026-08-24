# Cortex XDR Connector — UI component plan

Источники: `Docs/session-notes/UI_COMPONENT_VOCABULARY.md`, `UI_INTERFACE_STANDARD.md`,
`concepts/panels.md`. Основано на функционале `cortex-xdr-connector` (Incidents,
Alerts, Endpoints, IOCs, Scripts/Action Center).

## 0. Когда написан этот документ
Написан ДО `panels.py` — по правилу APP_PREPARATION_STANDARD.md §9: сначала план
компонентов, потом реализация строго по нему, без импровизации постфактум.

## 1. Компоненты

| Экран | Примитивы | Почему именно эти |
|---|---|---|
| Sidebar (left, not connected) | `ui.Stack`(v, align="stretch") + `ui.Button`("Где взять API key?" → help overlay) + `ui.Form`(connect_cortex_xdr) с лейблами на каждом `ui.Input` | Без карточек — паттерн CrowdStrike/Defender/Sentinel. Форма растянута на всю ширину сайдбара. |
| Connect form fields | labelled `ui.Input`(label, placeholder "Acme SOC Tenant") + labelled `ui.Input`(fqdn, placeholder "api-acme.xdr.us.paloaltonetworks.com") + labelled `ui.Input`(api_key_id, placeholder "12") + labelled `ui.Input`(api_key, type="password") | FQDN — отдельное обязательное поле, не выводимо из остальных (см. IDEAL_ONBOARDING.md п.1). |
| Help overlay | `ext.panel(slot="overlay")` + `ui.Markdown`(путь Console > Settings > Configurations > API Keys, чем Standard отличается от Advanced) | Единственное место с инструкциями — не дублируется в сайдбаре. |
| Sidebar (connected) | `ui.Stack`(v) + `ui.Text`(tenant fqdn) + `ui.Divider` + `_settings_button()` последним элементом | Disconnect живёт только в App settings — не дублируется здесь. |
| Empty (center, ничего не выбрано) | `ui.Empty`(message="Nothing to show here") | Канонический пустой центр, `center_overlay=True`. |
| Incidents (center) | `ui.Stack` + `ui.Header` + `ui.DataTable`(incident_id, description, severity Badge, status, host_count, created) | Таблица — рабочий список SOC, тот же паттерн, что Sentinel/Defender. |
| Alerts (center) | `ui.DataTable`(alert_id, name, severity Badge, category, host, action_taken, time) | Отдельный список алертов ниже уровня инцидента — Cortex XDR группирует alerts в incidents, но alert-уровень нужен для детального разбора. |
| Endpoints (center) | `ui.DataTable`(endpoint_name, status Badge, ip, os_type, isolation_status) + row action "Isolate"/"Unisolate" через `ui.Button` в ячейке | Изоляция — самое частое EDR-действие; кнопка в строке таблицы, без отдельного модального компонента (SDK его не предоставляет). |
| IOCs (center) | `ui.DataTable`(indicator, type, severity, reputation, expiration_date) + `ui.Form`(add IOC) над таблицей | Управление индикаторами — то же самое, что у CrowdStrike/Defender Custom Indicators. |
| App settings (center) | `ui.Stack` + список подключённых тенантов + `ui.Button`("Disconnect", variant="destructive") на каждый | Единственное место с disconnect, по стандарту. |

## 2. Ограничения словаря компонентов, повлиявшие на план
- Нет отдельного модального component для подтверждения перед isolate —
  используется kernel-level 2-step confirm для `action_type="write"`, а не
  собственный `ui.Dialog`.
- `ui.DataTable` не поддерживает вложенные детальные панели inline — переход
  к деталям инцидента/эндпоинта через `on_row_click` на отдельный overlay-панель,
  а не расширяемую строку.
- Все инпуты — с обязательным `ui.Text(variant="label")` над ними и
  контекстным placeholder, никогда не полагаемся на placeholder как замену лейбла.
