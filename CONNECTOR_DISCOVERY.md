# Cortex XDR Connector — Connector Discovery

**Дата discovery:** 2026-08-24. SIEM/SOAR-категория — "максимальный
функционал, полный максимум" заявлен для всей серии (Sentinel/CrowdStrike/
Defender/Cortex XDR/QRadar/Check Point/SentinelOne/Trend Micro), повторный
вопрос не требуется, тот же прецедент, что Zscaler/CircleCI/MuleSoft.

## 1. Что такое Cortex XDR архитектурно

Cortex XDR (Palo Alto Networks) — EDR/XDR платформа с per-tenant REST API на
`https://api-{fqdn}/public_api/v1/*`. В отличие от Sentinel (слой поверх ARM)
и от CrowdStrike (единый глобальный host с региональными вариантами),
у Cortex XDR каждый тенант получает СВОЙ регион-специфичный API host
(например `api-acme.xdr.us.paloaltonetworks.com`), который нельзя вывести
ни из ключа, ни из имени организации — виден только в диалоге создания
API-ключа.

## 2. Авторизация — Standard auth (статичный header), не Advanced (HMAC)

Cortex XDR поддерживает два режима: **Standard** (статичный
`Authorization: {api_key}` + `x-xdr-auth-id: {key_id}`) и **Advanced**
(per-request HMAC-SHA256 подпись nonce+timestamp). Коннектор использует
Standard — тот же компромисс простоты, что у CrowdStrike Falcon Connector
с OAuth2 bearer поверх TLS вместо ручной подписи каждого запроса.

## 3. Все запросы — POST с `request_data` конвертом

Cortex XDR REST API не следует привычной REST-семантике GET/POST по
ресурсам — КАЖДЫЙ вызов, включая чтение списков, идёт как `POST` на путь
вида `/incidents/get_incidents/` с телом `{"request_data": {...filters...}}`.
Это единообразно упрощает клиент (`cortex_client.api_post`), но означает,
что "list" операции физически являются POST-запросами с фильтрами внутри.

## 4. Ключевые домены API

- `/incidents/get_incidents/`, `/incidents/get_incident_extra_data/`,
  `/incidents/update_incident/` — SOC-триаж инцидентов. Смена статуса на
  что-либо начинающееся с `resolved` требует `resolve_comment` — собственное
  API-ограничение Cortex XDR (аналог classification-требования у Sentinel).
- `/alerts/get_alerts_by_filters/` — плоский список алертов, опционально
  привязанных к incident_id.
- `/endpoints/get_endpoints/`, `/endpoints/isolate/`, `/endpoints/unisolate/`,
  `/endpoints/scan/` — фактическая EDR-плоскость: изоляция хоста от сети
  почти мгновенно обрывает сетевой доступ, необратимое по своей природе
  действие до explicit unisolate.
- `/indicators/get_iocs/`, `/indicators/insert_jsons/`,
  `/indicators/remove/` — Custom Indicators (IOC) — hash/ip/domain/path,
  тот же паттерн, что watchlists/threat-intel у Sentinel и IOC management
  у CrowdStrike/Defender в этом портфеле.
- `/scripts/get_scripts/`, `/scripts/run_script/`,
  `/scripts/get_script_execution_results/` — Action Center: удалённый запуск
  предопределённых (approved) скриптов на endpoint-ах, самый "мощный и
  опасный" домен API — запускает произвольный approved-скрипт на живом хосте.

## 5. Коды ошибок

401 = неверный `api_key`/`api_key_id`. 403 = ключ существует, но роли не
хватает прав на нужный домен (Cortex XDR разделяет права по доменам:
Incident Management, Response Actions, и т.д. на уровне роли ключа) —
разные пользовательские сообщения для 401 vs 403, не общий "auth failed".

## 6. Ярусы функционала (максимум по заявленному объёму)

**Ярус 1:** connect (fqdn + key_id + key, Standard auth), list/get/update
incidents (status/severity/assigned_user/resolve_comment), list alerts.

**Ярус 2:** endpoints (list/isolate/unisolate/scan), IOCs
(list/create/remove).

**Ярус 3 (value-add + automation):** scripts (list/run/get_results) —
Action Center automation arm; `audit_cortex_tenant` — открытые
High/Critical инциденты без назначенного пользователя, число
disconnected endpoints.

Источники: `pan.dev/xsiam/reference` (Cortex XDR/XSIAM public API), Cortex
XDR Console > Settings > Configurations > API Keys (для FQDN/Standard vs
Advanced).
