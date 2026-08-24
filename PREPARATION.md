# Cortex XDR Connector — Preparation (Фаза 2.5, до кода)

**Дата:** 2026-08-24. Основано на `CONNECTOR_DISCOVERY.md`. SIEM/SOAR-серия —
"максимальный функционал, полный максимум" заявлен заранее, повторный вопрос
не требуется.

## 1. WHY BYOK

Cortex XDR живёт в собственном Palo Alto Networks тенанте клиента — Imperal
не брокерит доступ централизованно, тот же принцип, что CrowdStrike Falcon
Connector/Microsoft Defender for Endpoint Connector/Microsoft Sentinel
Connector в этом портфеле.

## 2. WHY fqdn — отдельное обязательное поле, а не выводимое

У Cortex XDR нет общего API-хоста — каждый тенант получает уникальный
регион-специфичный FQDN (`api-{tenant}.xdr.{region}.paloaltonetworks.com`),
видимый только в диалоге создания API-ключа и НЕ совпадающий с адресом
консоли управления. Без явного отдельного поля пользователь либо теряет
FQDN, либо путает его с URL консоли — оба случая ловятся только на первом
реальном вызове без явной ошибки, если не проверить заранее.

## 3. WHY Standard auth, а не Advanced (HMAC)

Advanced auth требует per-request nonce+timestamp HMAC-SHA256 подпись —
даёт защиту от replay-атак, но существенно усложняет клиент без выигрыша
поверх уже обязательного TLS. Тот же компромисс, что CrowdStrike Falcon
Connector делает с OAuth2 bearer вместо ручной подписи.

## 4. WHY resolve_comment обязателен при закрытии инцидента

Cortex XDR API возвращает ошибку при попытке перевести статус в
что-либо начинающееся с `resolved` без `resolve_comment` — собственное
серверное ограничение, аналогичное classification-требованию Sentinel.
`update_incident` явно требует resolve_comment при resolved-статусах и
объясняет это в описании инструмента, а не передаёт значение и ловит
ошибку постфактум.

## 5. WHY isolate_endpoint требует явного предупреждения о необратимости

Изоляция endpoint обрывает сетевой доступ пользователя почти мгновенно —
классический "дорогой откат" паттерн (аналог stop_ec2_instance/
delete_workflow в других коннекторах), но с ЖИВЫМ человеком на другом конце,
а не просто ресурсом. UI и описание инструмента явно называют hostname/
endpoint_id перед вызовом.

## 6. WHY run_script — отдельный узкий модуль, не смешан с endpoints

Запуск approved-скрипта на живом хосте — самое мощное и потенциально
деструктивное действие во всём API (произвольный, хоть и approved, код на
хосте). Выделен в собственный `handlers_scripts.py`, а не смешан с
`handlers_endpoints.py`, чтобы явные destructive-adjacent действия были
легко находимы при код-ревью — тот же принцип "explicit, narrow tools",
что применяется к delete_*/void_*/cancel_* инструментам в остальном
портфеле.

## 7. Scope (Ярус 1+2+3, максимум по заявленному объёму)

**Ярус 1:** connect_cortex_xdr (fqdn + key_id + key), list/get/update
incidents (status/severity/assigned_user/resolve_comment), list_alerts.

**Ярус 2:** endpoints (list/isolate/unisolate/scan), IOCs
(list/create/remove).

**Ярус 3 (value-add + automation):** scripts (list/run/get_results),
`audit_cortex_tenant` — открытые High/Critical инциденты без
assigned_user дольше N дней, число disconnected endpoints.

## 8. Ценообразование

Заполняется после сборки, тот же принцип, что Sentinel/Splunk/Zscaler/
MuleSoft: read дешевле write, run_script (destructive-adjacent) дороже
прямых list/get, audit_cortex_tenant (агрегирующий отчёт) дороже прямых
CRUD вызовов.
