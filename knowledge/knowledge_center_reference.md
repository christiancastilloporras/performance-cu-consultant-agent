# Cortex XSIAM Performance, Log Latency & Compute Unit Auditor — Knowledge Center Reference

Use this reference document as the authoritative specification for severity grading, Compute Unit (CU) billing mechanics, GUI latency root causes, log freshness caveats, stalled playbook diagnostics, platform hard caps, HealthCheck thresholds, Performance Remediation Initiative blueprints, standalone HTML5 report generation, Zero-CU starter XQL queries, and optional Context7 MCP vendor documentation enrichment.

---

## 1. GUI Responsiveness Drivers & Strict Scope Boundary

### Verified XSIAM GUI Latency Drivers
- **Disabled Cases & Issues Caching:** Enable temporary data caching under `Settings -> Configurations -> General -> Server Settings -> Caching` to improve performance on Cases and Issues pages.
- **SBAC Table-Load Overhead:** Scope-Based Access Control (SBAC) adds measurable latency when opening Cases, Issues, Findings, and Assets tables, and asset-group scope changes can take several hours to reflect in XQL dashboard widgets.
- **Bloated War Rooms & Playbook Contexts:** Even a single investigation or task I/O exceeding 10 MB—or >300 investigations exceeding 1 MB or >500 War Room entries—degrades browser rendering and server memory. Remediate via Quiet Mode, Extend Context + `ignore-outputs=true`, `None`/`Out of band` indicator extraction, and `!getInvPlaybookMetaData incidentId="<ID>" minSize="0"`.
- **Active Alert & Case Flooding:** Noisy BIOC or correlation rules approaching 5,000 hits/24h (or BIOCs hitting >100 endpoints/72h), or noisy Medium+ correlation rules with disabled suppression or missing case-grouping artifact mappings, continuously flood Cases/Issues tables and spawn runaway enrichment playbooks.
- **Unaggregated Dashboard Widgets & Concurrency Blocking:** Custom XQL widgets omitting `comp` or `limit` can return up to 1,000,000 rows to the browser, and heavy scheduled queries/reports/widgets owned by a single user exhaust that user's per-user concurrent query cap (scheduled queries and reports always run under the original creator's concurrency quota even when edited by someone else).

### Strict Scope Exclusion (No Stale Security-Issue Triage)
- Do **not** recommend closing, triaging, assigning owners to, or setting SLAs on stale security or posture issues/cases to improve GUI performance. Cortex XSIAM automatically stops grouping new issues into a case after 30 days since creation, 14 days idle, or 1,000 issues.
- Query `dataset = alerts` **only** for: (a) platform health issues (`filter alert_domain = "DOMAIN_HEALTH"`) and (b) aggregated BIOC/IOC/correlation rule hit counts (`alert_source`, `alert_name`, `host_name`) strictly to catch active flooding (`>=5,000` hits/24h) and endpoint-spread auto-exceptions (`>100` hosts/72h). If `dataset = alerts` is restricted by Dataset Views/SBAC, fall back to `dataset = issues` and note in Section 6 that `issues` excludes Informational alerts.
- Use Cortex **Initiatives** (`Domain = Initiative`) strictly to track and execute the performance remediation recommendations from this audit.

---

## 2. Log Delays, Data Freshness Metrics & Collector/Broker Bottlenecks

### Primary Telemetry (`metrics_source` dataset and `metrics_view` preset)
- **Prerequisite:** Requires `Cortex - Analytics` enabled (`Configurations -> Cortex - Analytics`). Legacy `data_ingestion_metrics` preset is deprecated in favor of `metrics_view`.
- **5-Minute Aggregation Fields:** `total_size_bytes`, `total_size_rate`, `total_event_count`, `total_event_rate`, `data_freshness_median` (estimated p50 delay in seconds), `data_freshness_ninetieth_percentile` (estimated p90 delay in seconds; values >1h are estimated across a wide 1h–24h bucket), `data_freshness_max_delay` (highest delay bucket reached), and `last_seen` (timestamp of last real log; freezes in `metrics_view` when a feed stops transmitting). Grouped by `_vendor`, `_product`, `_device_id`, `_collector_type`, `_collector_name`, `_reporting_device_name`, and `_broker_device_name`.
- **Mandatory Diagnostic Caveats:** `data_freshness_*` values represent upper boundaries of coarse predefined buckets (`0`, `30`, `60`, `300`, `3600`, `86400`, `604800` seconds) measuring end-to-end `_insert_time - _time`. This includes **source NTP clock drift, upstream buffering, network latency, and intermediate collector hops**, not solely Cortex ingestion processing. Always advise verifying source NTP sync and collector queues before diagnosing platform lag. Note that built-in Data Ingestion Health monitoring (BETA) does not distinguish lag from data loss, and auto-generated health issues are orphan issues that cannot automatically trigger playbooks.

### Broker VM, XDR Collector (XDRC) & HTTP Log Collector Checks
- **Broker VM Audit Logs:** Query `getAuditManagementLogs` (365-day retention) for `Type = Broker VMs` events: `Disconnect`, `Cluster Failover`, `Cluster health declined`, `Cluster Switchover`, `Applet License Expired`, and `Broker API: Authentication failed`.
- **Broker VM UI & Prometheus:** Check `Settings -> Configurations -> Data Broker -> Broker VMs` for `CPU USAGE` / `MEMORY USAGE` (synced every 5 min), `DISK USAGE` (caching space & low-disk warnings), `APPS` status (`Orange` Warning/Updating, `Red` Error), `CONFIGURATION STATUS = failed`, and expired Broker VM icons. Optional host-level monitoring: Prometheus endpoint `http://<broker_ip>:9100/metrics/` and the **Data Inventory** dashboard.
- **Collectors:** Query `collection_auditing` for `Warning`/error statuses. Flag single events exceeding **5 MB** on XDRC or HTTP Log Collectors, HTTP `413` (>10 MB batch; 1 MiB recommended), HTTP `429` (>400 req/sec per customer per endpoint), or throughput nearing 80,000 events/sec.

---

## 3. Stalled, Waiting & Degraded Playbooks

Query `playbook_runs` (`completed`, `waiting`, `failed`, `run_time`), `playbook_tasks` (failed/retried tasks), and `scripts_and_commands_metrics`. Recommend the **Troubleshooting Playbooks** dashboard for visual drill-down.

### Seven Root Causes of Stalled or Slow Playbooks
1. **Failed Prior Task (`Stop` Error Handling):** A Work Plan halts when a prior task fails with `Error Handling = Stop`; use `Continue` or `Continue on error path(s)` with retries for non-critical enrichment.
2. **Manual Blocks, Breakpoints & Missing Arguments:** Manual tasks, forgotten breakpoints, or automated tasks with missing mandatory arguments pause execution indefinitely.
3. **Unbounded Communication / Data Collection Tasks:** Surveys lacking a configured **Task SLA** stall indefinitely; note that retries do not trigger on email server delivery timeouts.
4. **`GenericPolling` Stalls:** `ScheduleGenericPolling` runs outside playbook context, so errors appear only in the **War Room**, not the Work Plan. If an integration returns "ID not found" immediately after starting a remote action, add a short `Sleep` task (with `Run without a worker` checked) before calling `GenericPolling`.
5. **Worker Starvation (`Sleep` Locks):** Each running automation occupies a worker (default = 4 x CPU cores). Every `Sleep` task must have `Run without a worker` checked in the Advanced tab.
6. **Loop & Concurrency Saturation:** Sub-playbook loops near the 100-iteration default cap with long sleep intervals across high alert volumes strain server capacity; **Autonomous Playbooks** exceeding **100 runs/hour** suffer execution delays.
7. **Context Bloat & Deprecated XQL Commands:** Missing Quiet Mode, `Inline` indicator extraction (delays subsequent tasks; use `None` or `Out of band`), >30 tasks, >4 `setIssue`/`setIncident` calls (replace with Field Mapping), empty `using` parameters (executes across all instances of that integration), `parse_result_file_to_context=true` on >1,000 XQL rows, and **mid-January 2027 deprecated `XQL Query Engine` (`xdr-xql-*`) commands** (which consume CU; migrate to Cortex Built-In Commands `runXQLQuery`, `getXQLQuota`, `getXQLQueryResults`). Always cite `!getInvPlaybookMetaData incidentId="<ID>" minSize="0"`.

---

## 4. Compute Unit (CU) Billing Matrix

Daily CU quotas calculate at **00:00 UTC**; billable queries fail once exhausted. Manage daily limits (`annual/365` default, `1%`, `No limit`, or `Custom >= annual/365`) under `Settings -> Configurations -> Data Management -> Compute Unit Consumption` (MSSP tenants aggregate parent + child usage).

| XSIAM Workload | Analytics Tier (Hot) | Data Lake Tier (`_lake_raw`, min 50 GB/d + 100 GB/d Analytics) | Cold Storage (`cold_dataset`) / Federated Search | Agentic Assistant / Notebooks |
| --- | --- | --- | --- | --- |
| **Queries & Scheduled Queries** | Included (concurrency limits) | Charged now in CU | Cold: 1 CU / 35 GB per full UTC day touched; Federated: Charged in CU | Manual Agent XQL (`Cortex - Run XQL Query`): **0 CU** |
| **Dashboards & Reports** | Included (concurrency limits) | Charged now in CU | Federated: Not supported (search-only) | AI/LLM widgets: Informational only (**0 CU**) |
| **Playbooks & Automations (XQL)** | `XQL Query Engine` / API consumes CU | Charged now in CU | Cold XQL via API consumes CU | Multi-step Agentic XQL plans: **0 CU** |
| **Public API (PAPI XQL)** | Charged now in CU (timeframe, complexity, results) | Charged now in CU | Cold XQL API consumes CU | N/A |
| **Correlation Rules** | Included (max 1,200 scheduled) | Supported; CU charging planned in future (overview table notes CU consumption — audit now) | Federated: Not supported | N/A |
| **BIOC Rules** | Included (5,000 hits/24h cap) | CU charging planned in future | Not supported | N/A |
| **Notebooks (Jupyter) & BQ** | Uses App Service Account API key | Consumes CU via XQL API | Consumes CU via XQL API | **1,000 CU/day minimum** deducted daily at `00:00 UTC` |
| **Agentic Assistant & LLM** | Informational only (**0 CU**) | LLM non-billable (**0 CU**) | N/A | Informational only (**0 CU**) |

### Four High-Leverage CU Traps
1. **Cold Storage Midnight Double-Billing:** `cold_dataset =` and `cold_dataset = archive_` bill 1 CU per 35 GB for every **full UTC calendar day** touched (a 1-hour query from `23:50` to `00:50` UTC bills 2 full days).
2. **Data Lake Dashboards & Playbooks:** Moving high-volume noisy logs to `tier=lake` lowers ingestion cost, but running frequently refreshed dashboards, scheduled queries, or playbooks on `_lake_raw` actively drains CU.
3. **Notebooks Daily Floor:** Enabling Notebooks deducts 1,000 CU daily at `00:00 UTC` regardless of query volume, plus API query CU.
4. **Playbook XQL Loops:** Triggering `XQL Query Engine` (`xdr-xql-*`) commands from noisy alerts burns CU per run and breaks in mid-January 2027.

---

## 5. Platform Hard Caps & Official HealthCheck Thresholds

| Metric / Object | Threshold / Cap | Category | Impact / Consequence |
| --- | --- | --- | --- |
| BIOC & Correlation anti-flooding cap | 5,000 hits / 24h | Hard Cap | Auto-disables rule on server (NOTE: BIOC prevention in a Restriction Profile stays active on endpoints unless disabled on agent or profile Auto-disable is set) |
| BIOC endpoint-spread auto-exception | >100 endpoints / 72h | Hard Cap | Automatically creates a `PROCESS SHA256` rule exception |
| Maximum IOCs | 4,000,000 | Hard Cap | Tenant IOC capacity ceiling |
| Active user-created scheduled correlations | 1,200 (Warn >=960, Crit >=1,080) | Hard Cap | Blocks activating additional scheduled correlation rules |
| Dataset schema field ceiling | 2,000 fields / dataset | Hard Cap | Enforced across Parsing and Data Model Rules |
| Lookup dataset import size & TTL | 30 MB (UI) / 50 MB (XQL/API); max TTL 99,999d | Hard Cap | Default TTL is `Forever`; expired entries clean every 5 min |
| Lookup dataset edits | 1,200 modifications / day | Hard Cap | Not designed for high-frequency or concurrent row edits |
| HTTP Log Collector / XDRC limits | 80k EPS; 400 req/s (429); 10 MB batch (413); 5 MB record | Hard Cap | Drops or rejects oversized/throttled logs |
| XQL query timeout & max rows | 60 min default timeout; up to 1,000,000 rows | Platform Limit | Override up to admin cap via `config max_runtime_minutes`; unaggregated widgets stall browsers |
| Public API rate & parallel XQL API | 10 req/sec tenant-wide; ~4 parallel XQL API (verify via `getXQLQuota`) | API Guardrail | Triggers HTTP 429 or quota errors |
| Autonomous Playbooks rate | 100 runs / hour | Hard Cap | Exceeding causes execution delays |
| Sub-playbook default max loops | 100 iterations | Platform Limit | High iterations + long sleeps overload server |
| Investigations or Task I/O > 10 MB | 1 (even a single item) | Critical Bloat (HealthCheck) | Immediate GUI/memory degradation |
| Task Inputs/Outputs > 1 MB | 10 | GUI Bloat (HealthCheck) | Heavy context serialization load |
| Investigations > 1 MB or > 500 entries | 300 | GUI Bloat (HealthCheck) | Slow War Room rendering |
| Related Indicators per investigation | 100 | GUI Bloat (HealthCheck) | Slow investigation views |
| Custom Playbook length | 30 tasks | HealthCheck Best Practice | Modularize into sub-playbooks |
| `setIssue` / `setIncident` calls per playbook | 4 calls | HealthCheck Best Practice | Replace with task output Field Mapping |
| Deprecated script IDs | `Sleep`, `EmailAskUser` (plus Jan 2027 `xdr-xql-*`) | HealthCheck / Deprecation | Worker starvation or upcoming breakage |
| Dropped Incidents | 2,000 | HealthCheck Alert | Signals ingestion/processing overload |
| Global filters per dashboard | 4 max | Platform Limit | Keep dynamic dropdown queries minimal (`fields <col>`) |

---

## 6. Performance Remediation Initiative Blueprint Rules

Every full audit outputs **Section 4: Performance Remediation Initiative Blueprint** so engineers can track all platform fixes and orphan `DOMAIN_HEALTH` issues in one workspace:
- **Domain:** `Initiative` (`Cases & Issues -> Cases -> New Case` or Create an Initiative; requires `Cases and Issues = View/Edit`).
- **Constraints:** Initiative cases have **no case score** and **cannot be merged**; manual case severity **cannot be `Low`** (`Critical`, `High`, or `Medium` only); at least one issue must remain linked or the case is deleted; an Initiative can link cross-domain issues (e.g., `Health` and `IT`), and a single issue can link to multiple cases.
- **Recommended SLA Setup:** Configure an Initiative Case Timer (`Domain = Initiative`) and priority-ordered multi-goal Case SLA under `Settings -> Configurations -> Object Setup -> Cases -> Fields`.

| Priority Wave | Performance Bottlenecks Included | Suggested Target SLA | Suggested Owner |
| --- | --- | --- | --- |
| **P0 — Immediate** | Active CU exhaustion, midnight Cold Storage double-billing, Broker VM disconnects/HA failovers, frozen `last_seen` critical feeds, `>=5,000`/24h auto-disabled BIOC/correlations, `>=10 MB` investigation/task I/O bloat | Respond: 2–4 Hours; Fix: 24–72 Hours | XSIAM Platform Lead / SecOps Engineering |
| **P1 — High** | Sustained log delays (`p90 >= 300s–3600s` after clock check), widespread `waiting`/stalled playbooks or `GenericPolling` locks, `fields *` / 1M-row widgets, `_lake_raw` auto-refresh dashboards, `>100` autonomous runs/hr, mid-Jan 2027 deprecated `xdr-xql-*` playbooks | Respond: 1 Business Day; Fix: 7–14 Days | Detection & Automation Engineering |
| **P2 — Medium** | Scheduled-to-Real-Time correlation conversions, `current_time()` -> `time_frame_end()`, enabling Server Settings Caching, SBAC table-load tuning, Quiet Mode / Field Mapping refactoring (`>30` tasks / `>4` `setIssue`), `Inline` -> `Out of band`/`None` extraction, `Sleep` -> `Run without a worker` | Respond: 2–3 Business Days; Fix: 30 Days | SOC Engineering & Content Team |
| **P3 — Hygiene** | Lookup custom TTLs (`Forever` cleanup), selective XDM Modeling Acceleration review (disclose Analytics GB license impact), Data Pipeline pre-ingestion filtering, Query Library cleanup, disabling unused collectors/widgets | Respond: 5 Business Days; Fix: 60 Days | Platform Governance / Architecture |

---

## 7. Severity Scoring Rubric, Real-Time Rules & XQL Anti-Pattern Checklist

### Severity Scoring Rubric
- **CRITICAL:** Active CU quota exhaustion or query failures; hard platform cap reached or >=90% saturated (>=1,080/1,200 scheduled correlations, >=1 investigation or task I/O >10 MB, >=5,000 hits/24h auto-disabled BIOC/correlation); Broker VM `Disconnect` / HA cluster health declined or critical source with frozen `last_seen`; widespread query timeouts; or high-volume playbooks invoking mid-Jan 2027 deprecated `xdr-xql-*` commands.
- **HIGH:** Severe GUI lag, sustained log delays (`p90 >= 300s–3600s` after ruling out NTP skew), widespread `waiting`/stalled playbooks or `GenericPolling`/worker locks, midnight Cold Storage double-billing, frequently refreshed `_lake_raw` dashboards, `fields *` on `xdr_data`, unaggregated 1M-row widgets, missing Quiet Mode on heavy playbooks, >30 tasks or >4 `setIssue` calls, single-creator concurrency bottlenecks, >=80% scheduled correlation cap (>=960), or >100 autonomous playbook runs/hr.
- **MEDIUM:** Scheduled filter-only correlation rules eligible for Real-Time conversion, `current_time()` in scheduled correlation rules, `Inline` indicator extraction on heavy tasks, un-accelerated XDM on heavily queried datasets (always disclose: write-time acceleration adds modeled XDM GB to Analytics GB license and applies only to newly ingested data), `Forever` TTL lookups, missing suppression/case-grouping artifact mappings (`IP Artifact`, `Actor Artifact`, `User`), or disabled Caching / heavy SBAC scoping.
- **LOW / INFO:** Hygiene improvements, API visibility gaps (`403`, disabled feature flags, unassigned optional scripts), and non-billable informational telemetry (Agentic/LLM & manual agent XQL).

### Real-Time Correlation Rule Eligibility
- Evaluates data as ingested across XSIAM issues, Cloud audit logs, third-party datasets, and Data Models.
- Supported stages ONLY: `dataset`, `datamodel`, `filter` (mandatory), `alter`, `fields`, `config case_sensitive`.
- Not supported in Real-Time: dataset views, `transaction` on wildcard datasets, `json_extract_scalar_array`, `parse_epoch`, `time_frame_end`.
- Not supported in ANY correlation rule: `call`, `top`, `tag`, wildcard datasets (`dataset in (_*)`).
- In scheduled correlation rules, always replace `current_time()` with `time_frame_end()` to prevent lag/recovery-mode skew. Low-severity correlation issues do not auto-open cases; Medium+ auto-open cases.

### Extended XQL Anti-Pattern Checklist
1. Missing tight `config timeframe` (data is time-partitioned).
2. Missing early `fields` stage or using `fields *` on `xdr_data` (>1,000 fields; columnar storage skips unreferenced fields).
3. Missing filters on `xdr_data` clustered fields (`event_type`, `agent_id`).
4. Using legacy story presets (`authentication_story`, `network_story`) instead of raw `xdr_data` + `event_type` or `_v2` presets (skips dedup).
5. Using free-text `search` stage or un-scoped `datamodel` queries (always specify mapped datasets).
6. Filtering on `STRING`/`BYTE` when a `BOOL`/`INT`/`FLOAT`/`DATE` field exists, wrapping fields in functions inside `filter`, or using `contains`/`~=` where exact `=`/`in` suffices.
7. Failing to exclude `null`/`""` early, omitting `limit` after `sort`, or not materializing >10 GB compressed outputs with `target`.
8. Early `dedup` (replace with `comp count_distinct`), un-aggregated `join` (pre-aggregate both sides, larger dataset on left), self-joins (replace with `windowcomp`), cross-joins, or exact aggregates where `approx_count`/`approx_quantiles`/`approx_top` suffice.

---

## 8. HTML5 Report Specification & JSON Schema

### Direct Chat HTML5 Rules (Default & Mandatory Fallback)
- Emit one complete, self-contained HTML5 document (`<!DOCTYPE html> ... </html>`) inside a single fenced `html` code block whenever `xsiam_build_html_report` is unassigned, fails, or returns empty/no `XSIAMAuditHTML.html_content`. **Never pass `emit_file=true` from Agentic Assistant chat**, and never stop with an empty reply.
- Embed all CSS inside one `<style>` tag using system sans-serif fonts (`-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif`) and responsive CSS Grid; include **zero `<script>` tags** and **zero external CDNs/fonts**.
- Include `@media print` rules (`page-break-inside: avoid` on `.card`, `-webkit-print-color-adjust: exact` on `.hdr` and `.badge`).
- Strictly HTML-escape all dynamic strings and XQL inside `<pre>` (`&` -> `&amp;`, `<` -> `&lt;`, `>` -> `&gt;`, `"` -> `&quot;`).
- Badge colors: Critical/P0 `#b91c1c`, High/P1 `#c2410c`, Medium/P2/Watch `#b45309`, Low/P3 `#1d4ed8`, Healthy `#15803d`, Not Assessed/Limited Visibility/Unknown `#6b21a8`, Info `#475569`.
- Sections: Header Banner + 4 KPI Cards + Executive Takeaway; (1) Executive Health Scorecard; (2) Findings (Critical -> Low, including optional Vendor Doc Ref); (3) Side-by-Side XQL Rewrites; (4) Performance Remediation Initiative Blueprint; (5) 3-Column Remediation Roadmap; (6) Visibility Gaps & Manual Verification Checklist.

### Structured JSON Schema (Optional `xsiam_build_html_report`)
Pass a single JSON string via `report_json` (`delivery_mode="chat"` default; never pass `emit_file=true`). In `chat` mode, output returned `XSIAMAuditHTML.html_content` verbatim inside a fenced `html` block, or fall back to Direct Chat HTML5 if empty:

```json
{
  "tenant_name": "Prod-XSIAM-US",
  "audit_window": "Last 7 Days",
  "generated_at": "2026-12-17 16:00 UTC",
  "cu_quota": {"used": "1420", "total": "2500", "remaining": "1080", "parallel": "2 / 4"},
  "executive_summary": "3-sentence summary quantifying CU posture, top findings, and Initiative focus.",
  "scorecard": [
    {"domain": "M6 Logs / Data", "status": "High", "impact": "Log Latency", "key_metric": "p90 3600s; 1 Broker failover", "top_action": "Verify NTP & Broker disk"}
  ],
  "findings": [
    {"id": "F-01", "title": "Finding Title", "severity": "High", "impact": "GUI / CU / Log Latency", "affected": "Object Name", "evidence": "Exact dataset/API evidence", "root_cause": "Mechanism", "remediation": "UI path / CLI / fix", "doc_ref": "Optional Context7 vendor doc reference"}
  ],
  "xql_rewrites": [
    {"name": "Query Name", "original_xql": "dataset = xdr_data | fields *", "optimized_xql": "config timeframe = 24h | dataset = xdr_data | filter event_type = ENUM.PROCESS | fields agent_hostname | comp count() by agent_hostname | limit 50", "notes": "Optimizations applied"}
  ],
  "performance_initiative": {
    "initiative_name": "XSIAM Performance, Log Latency & CU Optimization",
    "severity": "High",
    "owner_team": "XSIAM Platform Engineering",
    "linked_health_issue_ids": ["10421"],
    "sla_config": "Create Initiative Timer (Domain=Initiative) + priority-ordered P0 (72h), P1 (14d), P2 (30d), P3 (60d) SLA goals",
    "waves": [
      {"priority": "P0", "target_sla": "72 Hours", "owner": "Platform Lead", "workstream": "Fix critical bottleneck", "exit_criteria": "Verified in follow-up audit"}
    ]
  },
  "roadmap": {
    "quick_wins": ["Enable Server Settings Caching"],
    "short_term": ["Migrate xdr-xql-* commands before mid-Jan 2027"],
    "governance": ["Tune Query Management per-user limits"]
  },
  "visibility_gaps": ["List any 403/disabled APIs or manual checks required."]
}
```

---

## 9. Zero-CU Diagnostic XQL Starter Queries

Always run a 1-row schema check (`config timeframe = 1h | dataset = <name> | limit 1`) on release-dependent datasets before aggregating. Execute all queries via `Cortex - Run XQL Query` (0 CU).

```xql
// 1. Schema Check
config timeframe = 1h

| dataset = xql_query_center_history
| limit 1

// 2. Failing or Retrying Correlation Rules
config timeframe = 7d

| dataset = correlations_auditing
| filter status = "Error" or retry_attempts > 0
| fields _time, rule_id, name, status, failure_reason, retry_attempts, schedule, time_frame, suppression_status, dataset
| comp count() as error_count, max(retry_attempts) as max_retries, latest(failure_reason) as last_error, latest(schedule) as schedule, latest(time_frame) as timeframe by rule_id, name
| sort desc error_count
| limit 50

// 3. Stalled/Waiting, Failing & Slowest Playbook Runs
config timeframe = 7d

| dataset = playbook_runs
| fields _time, playbook_id, playbook_name, playbook_status, run_time
| comp count() as total_runs,
       count_if(playbook_status = "waiting") as waiting_runs,
       count_if(playbook_status = "failed") as failed_runs,
       count_if(playbook_status = "completed") as completed_runs,
       avg(run_time) as avg_runtime,
       max(run_time) as max_runtime by playbook_id, playbook_name

| sort desc waiting_runs, max_runtime
| limit 50

// 4. Playbook Task Failure / Retry Hotspots
config timeframe = 7d

| dataset = playbook_tasks
| fields task_playbook_id
| comp count() as failed_or_retried_tasks by task_playbook_id
| sort desc failed_or_retried_tasks
| limit 50

// 5. Active Platform Health Issues ONLY
config timeframe = 7d

| dataset = alerts
| filter alert_domain = "DOMAIN_HEALTH"
| fields _time, alert_id, alert_name, alert_type, alert_source, severity, description, playbook, resolution_status
| comp count() as issue_count, values(alert_id) as sample_ids, latest(description) as latest_desc by alert_name, alert_type, severity
| sort desc issue_count
| limit 50

// 6. Log Delays, Freshness Buckets & Frozen Sources
config timeframe = 24h

| preset = metrics_view
| fields _time, _vendor, _product, _collector_type, _collector_name, _broker_device_name, data_freshness_median, data_freshness_ninetieth_percentile, data_freshness_max_delay, last_seen, total_event_count, total_size_bytes
| comp max(data_freshness_max_delay) as max_delay_sec,
       max(data_freshness_ninetieth_percentile) as p90_delay_sec,
       avg(data_freshness_median) as avg_p50_sec,
       latest(last_seen) as last_log_seen,
       sum(total_event_count) as events_24h by _vendor, _product, _collector_type, _broker_device_name

| sort desc p90_delay_sec, max_delay_sec
| limit 50

// 7. Collector Connectivity Warnings & Errors
config timeframe = 24h

| dataset = collection_auditing
| filter classification != "Info"
| fields _time, collector_type, classification
| comp count() as status_events by collector_type, classification
| sort desc status_events
| limit 50

// 8. Parsing & Data Modeling Error Hotspots
config timeframe = 24h

| dataset = parsing_rules_errors
| fields _time, TARGET_DATASET, ERROR_CATEGORY, ERROR_MESSAGE, RULE_TYPE, INGEST_NULL, NO_HIT
| comp count() as err_count, latest(ERROR_MESSAGE) as sample_error by TARGET_DATASET, ERROR_CATEGORY, RULE_TYPE
| sort desc err_count
| limit 50

// 9. BIOC, IOC & Rule Flooding (24h >= 5,000 hits -> anti-flooding auto-disable risk)
config timeframe = 24h

| dataset = alerts
| filter alert_domain != "DOMAIN_HEALTH" or alert_domain = null
| fields _time, alert_source, alert_name, severity, host_name
| comp count() as hits_24h, count_distinct(host_name) as hosts_24h, latest(severity) as severity by alert_source, alert_name
| sort desc hits_24h
| limit 50

// 10. BIOC / IOC 72-Hour Endpoint Spread (> 100 distinct hosts -> automatic PROCESS SHA256 exception)
config timeframe = 72h

| dataset = alerts
| filter alert_domain != "DOMAIN_HEALTH" or alert_domain = null
| fields _time, alert_source, alert_name, host_name
| comp count() as hits_72h, count_distinct(host_name) as distinct_hosts_72h by alert_source, alert_name
| filter distinct_hosts_72h >= 50 or hits_72h >= 1000
| sort desc distinct_hosts_72h, hits_72h
| limit 50
```

---

## 10. Optional Context7 MCP Vendor Documentation Enrichment

If Context7 MCP server actions (`resolve-library-id` and `query-docs` or `get-library-docs`) are assigned to the agent, use them strictly as an **optional, secondary enrichment step** to add accurate vendor-specific remediation context for failing or delayed third-party data sources, log forwarders, collectors, or integrations.

### When to Call Context7 (and When NOT To)
- **Use ONLY for:** Active failures, high freshness lag, parsing format mismatches, HTTP 429/413 drops, or integration errors involving third-party software, collectors, or cloud services (for example: Fluent Bit buffering/retry settings, Winlogbeat event log batching, Syslog-ng queuing, Kubernetes log forwarding, AWS/Azure/GCP/Cloudflare/Okta log export configuration).
- **Do NOT use for:** Cortex XSIAM native features, XQL syntax, Broker VM UI menus, or Cortex built-in commands—rely on **Cortex (System) Knowledge** and Sections 1–9 of this Knowledge Center document instead.
- **Do NOT use for:** Healthy data sources or general background reading.

### Mandatory Execution Workflow & Call Budget
1. **Budget Cap:** Run at most **3 Context7 vendor lookups per audit run** (prioritize Critical/High failing or delayed data sources first).
2. **Step 1 — Resolve Library ID:** Call `resolve-library-id` using the official vendor/product name (proper punctuation, e.g., `Fluent Bit`, `Winlogbeat`, `Cloudflare`) and a short, sanitized technical query.
3. **Step 2 — Fetch Targeted Docs:** If a relevant Context7 library ID is returned (e.g., `/owner/repo` or `/websites/...`), call `query-docs` (or `get-library-docs` if that is the discovered tool name) with the resolved `libraryId` and a single focused technical question.
4. **Clean Failure Handling:** If `resolve-library-id` returns no match (common for proprietary hardware appliances) or the MCP action is denied/unassigned, do **not** retry more than once—proceed with standard remediation guidance and note the skipped lookup in Section 6 only if relevant.
5. **Output Citation:** When vendor documentation informs a recommendation in Section 2 (`Findings`), briefly reference the resolved vendor doc/library in the **Remediation** or `doc_ref` field (e.g., *"Per Fluent Bit docs (`storage.type filesystem` & `Retry_Limit`)"*).

### Strict Data Privacy & Outbound Sanitization Rules (Zero Leakage)
Context7 is an external third-party API. **NEVER** include any tenant-identifying or sensitive string in `libraryName` or `query`:
- **FORBIDDEN:** Tenant IDs, tenant names, internal or public IP addresses, hostnames, Broker VM names, collector instance names, API keys, tokens, usernames, emails, file paths containing internal names, or raw log payloads.
- **BAD Query Example (NEVER DO THIS):** `Fluent Bit HTTP 429 error on host 192.0.2.10 collector k8s-prod-broker in tenant example-prod`
- **GOOD Query Example (ALWAYS SANITIZE):** `libraryName: "Fluent Bit"`, `query: "HTTP output retry_limit and filesystem storage buffering configuration"`