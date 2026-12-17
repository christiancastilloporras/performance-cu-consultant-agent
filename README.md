# Cortex XSIAM Performance, Log Latency & Compute Unit Auditor Agent

A read-only, **Zero-CU** custom AI agent for the **Palo Alto Networks Cortex XSIAM Agentic Assistant Hub** that audits everything degrading tenant performance—**GUI responsiveness**, **log ingestion delays**, **stalled or worker-starved playbooks**, **noisy detection rules**, and **Compute Unit (CU) consumption**—optionally enriches third-party datasource remediations via **Context7 MCP**, and turns findings into ready-to-apply XQL rewrites, a **Performance Remediation Initiative Blueprint**, and a standalone offline **HTML5 report**.

---

## Table of Contents

- [Target & Scope of the Agent](#target--scope-of-the-agent)
- [Main Benefits](#main-benefits)
- [Key Use Cases](#key-use-cases)
- [Architecture Overview](#architecture-overview)
- [What the Agent Audits (6 Core Modules)](#what-the-agent-audits-6-core-modules)
- [Repository Structure](#repository-structure)
- [Prerequisites & RBAC Permissions](#prerequisites--rbac-permissions)
- [Implementation Guide](#implementation-guide)
  - [Path A: 5-Minute Zero-Script Quick Start (Recommended)](#path-a-5-minute-zero-script-quick-start-recommended)
  - [Path B: Companion HealthCheck-xsiam Playbook (Optional)](#path-b-companion-healthcheck-xsiam-playbook-optional)
  - [Path C: Optional Add-Ons (Context7 MCP, HTML Renderer & Static API Wrappers)](#path-c-optional-add-ons-context7-mcp-html-renderer--static-api-wrappers)
- [How to Use the Agent](#how-to-use-the-agent)
- [Customizing Thresholds for Your Tenant](#customizing-thresholds-for-your-tenant)
- [Known Platform Limitations & Troubleshooting](#known-platform-limitations--troubleshooting)
- [Disclaimer & Security Guidance](#disclaimer--security-guidance)

---

## Target & Scope of the Agent

### Target Platform & Audience
- **Platform:** Palo Alto Networks **Cortex XSIAM 3.x / 4.0+** (Agentic Assistant Hub).
- **Intended Users:** XSIAM Platform Administrators, SecOps Engineers, Detection & Automation Engineers, MSSP Operators, and Professional Services / Implementation Architects.

### Primary Target (In Scope)
The agent is engineered exclusively to **discover, quantify, root-cause, and remediate tenant performance and Compute Unit bottlenecks**:
1. **Compute Unit (CU) Consumption & XQL Efficiency:** Daily quota burn, parallel XQL API contention, Cold Storage midnight calendar-day double-billing, Cortex Data Lake (`_lake_raw`) active and planned CU charges, Notebooks daily CU floor, and expensive XQL anti-patterns.
2. **GUI & Dashboard Responsiveness:** Slow custom XQL widgets (unaggregated or missing `limit`, pulling up to 1,000,000 rows), per-user XQL concurrency blocking, disabled Cases & Issues Caching, SBAC table-load overhead, and bloated War Rooms / investigation contexts.
3. **Log Delays & Ingestion Pipeline Health:** End-to-end log freshness lag (`p50`, `p90`, `max` delay buckets), frozen/silent data sources (`last_seen`), Broker VM disconnects/HA failovers/resource pressure, collector warnings, oversized events (>5 MB), HTTP Collector rate/size errors (`429`/`413`), parsing errors, disabled/unaccelerated Data Model (XDM) rules, and optional vendor documentation enrichment via **Context7 MCP** for failing third-party collectors/forwarders.
4. **Stalled, Waiting & Degraded Playbooks:** Waiting/stalled playbook runs, failing/retrying tasks, `Stop` error-handling blocks, `Sleep` worker locks, `GenericPolling` stalls, runaway sub-playbook loops, Autonomous Playbook hourly cap saturation, context bloat, and **mid-January 2027 deprecated `XQL Query Engine` (`xdr-xql-*`) commands**.
5. **Detection Engine Noise & Flooding:** Scheduled correlation rule caps (1,200), timeouts/delayed runs, Real-Time conversion candidates, `current_time()` recovery bugs, BIOC/correlation anti-flooding auto-disables (`>=5,000` hits/24h), BIOC endpoint-spread auto-exceptions (`>100` hosts/72h), and IOC capacity limits (4,000,000).
6. **Structured Performance Tracking:** Packaging platform performance fixes and orphan `DOMAIN_HEALTH` issues into a prioritized **Performance Remediation Initiative** (`Domain = Initiative`) with P0–P3 target SLAs.

### Explicit Exclusions (Out of Scope)
- **No Stale Security/Posture Alert Triage:** The agent will **not** recommend closing stale security alerts or triaging SOC backlogs to "speed up the GUI." Cortex XSIAM automatically caps case growth (30 days since creation, 14 days idle, or 1,000 issues per case).
- **Strictly Read-Only Execution:** The agent never modifies, disables, or deletes rules, playbooks, widgets, or tenant settings. It produces verified remediation steps, exact UI navigation paths, War Room CLI verification commands, and before/after XQL rewrites for human execution.

---

## Main Benefits

| Benefit | How the Agent Delivers It |
| --- | --- |
| **Zero-CU Self-Discipline** | Runs all XQL diagnostics exclusively through the native `Cortex - Run XQL Query` action (0 CU; Agentic/LLM usage is also non-billable) and explicitly forbids billable `/public_api/v1/xql/start_xql_query` calls—so auditing never worsens the compute load it is diagnosing. |
| **5-Minute No-Code Deployment** | Achieves ~85–90% of a complete tenant performance audit using only built-in Cortex XSIAM actions (`Cortex - Run XQL Query`, `getXQLQuota`, `getAuditManagementLogs`, optional `getCases`)—zero custom Python scripts or extra API keys required to start. |
| **Live Vendor Doc Context (Optional Context7 MCP)** | When failing or delayed third-party collectors/forwarders (e.g., Fluent Bit, Winlogbeat, Kubernetes, cloud SDKs) are detected, optionally pulls current vendor configuration docs via Context7 MCP under strict zero-leakage sanitization (max 3 lookups/run). |
| **Release-Resilient Queries** | Uses a **Schema-First** pattern (`config timeframe=1h \| dataset=<name> \| limit 1`) before aggregating telemetry datasets so column differences across XSIAM versions never cause broken queries. |
| **Prevent Breaking Changes Early** | Flags playbooks still using deprecated `XQL Query Engine` (`xdr-xql-*`) commands before the **mid-January 2027** `Core` pack deprecation deadline and audits `_lake_raw` rules ahead of future Data Lake CU enforcement. |
| **Executive-Ready Offline HTML5 Output** | Produces single-file HTML5 reports directly in chat (inline CSS, zero JavaScript, zero external CDNs, print-to-PDF ready, HTML-escaped XQL blocks)—with an optional hardened Python renderer for Cortex Lists or email delivery. |
| **Actionable Remediation Governance** | Converts scattered technical findings and orphan `DOMAIN_HEALTH` issues into a single ready-to-create Cortex **Performance Remediation Initiative** organized into P0–P3 workstreams and target SLAs. |
| **Least-Privilege Security** | Respects the interacting user's existing RBAC and SBAC boundaries, keeps external MCP actions approval-gated by default, and never exposes raw `core-api-post`/`put`/`delete` commands to the LLM. |

---

## Key Use Cases

1. **Post-Deployment & Go-Live Tenant Health Readiness:** Validate new XSIAM tenants for parsing errors, log freshness delays, Broker VM stability, XDM mapping health, and baseline query efficiency before handing off to SOC operations.
2. **Compute Unit (CU) Quota Spike Triage & Cost Optimization:** Rapidly pinpoint top CU-consuming queries, Cold Storage queries crossing midnight UTC (billing 2 full days for a 1-hour scan), `_lake_raw` dashboards/scheduled queries, playbook XQL drains, and Notebooks daily floors.
3. **GUI Slowness & Dashboard Latency Troubleshooting:** Identify unaggregated custom widgets returning up to 1,000,000 rows, single-user scheduled-query concurrency bottlenecks, disabled Cases & Issues Caching, SBAC table-load overhead, and oversized War Room contexts (`>1 MB` / `>=10 MB` / `>500` entries).
4. **Log Pipeline, Silent Feed & Third-Party Forwarder Troubleshooting:** Catch frozen data sources (`last_seen`), high `p90` ingestion delays (distinguishing NTP clock drift and upstream buffering from platform lag), Broker VM disconnects/HA failovers, collector HTTP `429`/`413` or `>5 MB` event drops, and retrieve exact third-party forwarder retry/buffering syntax via optional Context7 MCP.
5. **Automation Stability & 2027 Deprecation Readiness:** Detect `waiting`/stalled playbooks, failing or retrying tasks, `Sleep` worker exhaustion, `GenericPolling` stalls, Quiet Mode gaps, and `xdr-xql-*` tasks requiring migration to Cortex Built-In Commands (`runXQLQuery`, `getXQLQuota`, `getXQLQueryResults`).
6. **Recurring Monthly/Quarterly MSSP & Executive Reviews:** Run standardized 7-day audits across customer tenants, archive offline HTML5/PDF reports, and track remediation closure inside a dedicated Performance Initiative.

---

## Architecture Overview

The agent uses a **3-Tier Hybrid Architecture** designed to maximize visibility with minimal setup and zero Compute Unit overhead:

```text
+---------------------------------------------------------------------+

| Cortex XSIAM Agentic Assistant Hub |
| Custom Agent: "XSIAM Performance & CU Auditor" |
| - Specific Instructions (2,440 chars ASCII, strictly < 2,500) |
| - Enrich Knowledge: Cortex System Knowledge + Knowledge Center |
+----------------------------------+----------------------------------+
|
          +------------------------+------------------------+
          v                                                 v
+----------------------------------+      +----------------------------------+

| TIER 1: Zero-CU Built-Ins | | TIER 2 & 3: Optional Add-Ons |
| (Works Out of the Box) | | (Deploy Only If Needed) |
+----------------------------------+      +----------------------------------+

| * Cortex - Run XQL Query (0 CU) | | * Tier 2 (Companion Playbook): |
| - xql_query_center_history | | Run HealthCheck-xsiam -> |
| - correlations_auditing | | paste JSON export into chat |
| - playbook_runs / tasks | | |
| - scripts_and_commands_metrics | | * Tier 3 (Optional MCP/Scripts): |
| - metrics_source/metrics_view | | - Context7 MCP (Generic MCP) |
| - parsing_rules_errors | | 3rd-party vendor docs only |
| - collection_auditing | | (max 3/run, zero PII/IPs) |
| - alerts (DOMAIN_HEALTH & | | - xsiam_build_html_report |
| BIOC/IOC flood hits) | | (List/Email HTML delivery) |
| * getXQLQuota (Built-in cmd) | | - Read-only Core REST API / |
| * getAuditManagementLogs (cmd) | | Cortex MCP static readers |
| * getCases (Optional cmd) | | |
+----------------------------------+      +----------------------------------+
```

---

## What the Agent Audits (6 Core Modules)

| Module | Data Sources & Actions | Key Bottlenecks & Thresholds Checked |
| --- | --- | --- |
| **M1: CU & XQL Efficiency** | `getXQLQuota`, `xql_query_center_history` | Daily CU quota & parallel API headroom; Simulated CU & duration hotspots; single-creator concurrency caps (scheduled jobs count against creator); 60-min timeout; `cold_dataset` 1 CU/35 GB midnight 2-day billing; `_lake_raw` queries; Notebooks 1,000 CU/day floor; `fields *`, missing `event_type`/`agent_id`, legacy presets, early `dedup`, unaggregated/self-joins. |
| **M2: Correlation Rules** | `correlations_auditing` (+ optional rule API) | Active scheduled cap (1,200 max; warn >=960, crit >=1,080); `Query timeout` / `Delayed rule` errors & retries; schedule vs. lookback overlap; Real-Time conversion eligibility; `current_time()` vs. `time_frame_end()`; >=5,000 hits/24h auto-disable; missing suppression/case-grouping artifacts; `_lake_raw` rules. |
| **M3: GUI & Dashboards** | `xql_query_center_history` (widgets) + optional Dashboard JSON / widget script | Custom XQL widgets missing `comp` or `limit` (up to 1,000,000 rows); `_lake_raw`/`cold_dataset` dashboard refreshes; heavy script widgets; >4 global filters or expensive dynamic dropdowns; Server Settings **Caching**; SBAC table-load overhead. |
| **M4: BIOC & IOC Rules** | `dataset = alerts` (`alert_source`, `alert_name`, `host_name`) + optional BIOC/IOC API or `HealthCheck-xsiam` | 24h match counts nearing >=5,000 hits/24h auto-disable (warns that server-disabled BIOCs remain enforced on endpoints via Restriction Profiles); 72h endpoint spread >100 hosts (automatic `PROCESS SHA256` exception); broad regexes; 4,000,000 IOC ceiling. |
| **M5: Playbooks & Automations** | `playbook_runs`, `playbook_tasks`, `scripts_and_commands_metrics` (+ `HealthCheck-xsiam` / `!getInvPlaybookMetaData`) | `waiting`/stalled runs; failed & retried tasks; `Stop` error blocks; `Sleep` holding workers (must use `Run without a worker`); `GenericPolling` War Room failures; loops nearing 100 iterations; >100 Autonomous Playbook runs/hr; HealthCheck bloat (>30 tasks, >4 `setIssue`, >=10 MB or >1 MB / >500 entries); missing Quiet Mode / `ignore-outputs`; `Inline` indicator extraction; empty `using`; **mid-Jan 2027 deprecated `xdr-xql-*` commands**. |
| **M6: Log Delays & Data Health** | `metrics_source` / `metrics_view`, `parsing_rules_errors`, `collection_auditing`, `alerts` (`DOMAIN_HEALTH`), `getAuditManagementLogs`, optional **Context7 MCP** | `data_freshness_median` / `p90` / `max_delay` buckets (accounting for NTP clock drift & upstream buffering); frozen `last_seen` sources; Broker VM `Disconnect`, `Cluster Failover`, `Cluster health declined`, disk/CPU/RAM; XDRC >5 MB events; HTTP Collector `429` (>400 req/s) / `413` (>10 MB batch); `Compile`/`Data format`/`Runtime` parsing errors; 2,000-field dataset cap; disabled/unaccelerated XDM (with Analytics GB license disclosure); lookup limits (30/50 MB, 1,200 edits/day, `Forever` TTL); vendor doc enrichment on failing 3rd-party forwarders. |

---

## Repository Structure

```text
xsiam-performance-cu-auditor/
├── .gitignore                                 # Blocks accidental commits of tenant HTML/JSON reports and keys
├── README.md                                  # Project documentation & deployment guide (this file)
├── agent/
│   └── specific_instructions.txt              # Pure 7-bit ASCII prompt (2,440 chars LF / 2,466 CRLF)
├── knowledge/
│   └── knowledge_center_reference.md          # Upload to Cortex Knowledge Center (thresholds, CU, Context7, XQL, HTML5)
├── queries/
│   └── zero_cu_diagnostic_queries.xql         # Standalone copy of all 10 Zero-CU diagnostic XQL starter queries
├── scripts/
│   ├── xsiam_build_html_report.py             # Optional hardened Python3 HTML5 renderer (chat / List / email)
│   └── xsiam_build_html_report.yml            # Optional importable Cortex Script YAML with Outputs pre-declared
└── examples/
    └── sample_report_schema.json              # Sample JSON payload (with Context7 doc_ref) for xsiam_build_html_report
```

---

## Prerequisites & RBAC Permissions

Before creating the agent, verify your Cortex XSIAM role under **Settings → Configurations → Access Management → Roles**. Enable automation permissions in Cortex's required dependency order:

1. **Investigation & Response → Automations:**
   - `Scripts = Enabled` *(must be enabled first; add `Create Scripts` if deploying optional Python scripts)*
   - `Playbooks = Enabled`
2. **Cases & Issues:** `Cases and Issues = View/Edit` *(required for `getCases`, viewing playbook results, and creating Performance Initiatives)*
3. **Configurations → Auditing:** `View` *(required for `getAuditManagementLogs`)*
4. **Configurations → Public API:** `View/Edit` *(required for `getXQLQuota` / Compute Unit Consumption visibility)*
5. **Investigation & Response → Query Center:** `View` *(or `View/Edit`; confirm your role's **Dataset Views** do not exclude `alerts` if auditing M4 BIOC/IOC flooding)*
6. **Threat Management:** `Detection Rules = View` and `Threat Intelligence = View`
7. **Cortex Agentic Assistant:** `View/Edit` with these sub-permissions checked:
   - `Interact with Agents`
   - `Manage Actions`
   - `Manage Agents` *(add `Agents Admin` if editing public or other users' agents)*
8. **Analytics Prerequisite for Log Freshness:** Ensure `Cortex - Analytics` is enabled (`Configurations → Cortex - Analytics`) so `metrics_source`, `metrics_view`, and `DOMAIN_HEALTH` ingestion metrics populate.

---

## Implementation Guide

### Path A: 5-Minute Zero-Script Quick Start (Recommended)

This path requires **zero custom Python code** and **zero extra API keys**, and activates all 6 audit modules plus direct-in-chat standalone HTML5 reporting.

#### Step 1: Register the Built-In Commands as Agent Actions
1. Open the **Agentic Assistant** panel (top-right icon), expand the menu, and open **Agentic Assistant Hub → Actions**.
2. Click **Register new action** → select **Type: Command** and register these built-in Cortex commands one by one:
   - **`getXQLQuota`** — Goal: *Retrieve daily Compute Unit quota, remaining balance, and parallel XQL API query limits.*
   - **`getAuditManagementLogs`** — Goal: *Query Management Audit Logs for Broker VM disconnects/failovers, disabled XDM Data Model Rules, Query Management edits, and Scope Edits.*
   - **`getCases`** *(Optional)* — Goal: *Check whether a Performance Remediation Initiative (`Domain = Initiative`) already exists before proposing a new one.*
3. On each action, **uncheck `Mark action as sensitive to require user approval`** (all three are strictly read-only) so multi-step audit plans execute smoothly without manual interruption.

> **Note on `getAlerts`:** Do **not** register an unconstrained `getAlerts` command to replace Zero-CU XQL aggregation. `getAlerts` can return up to 250 MB of unaggregated JSON and will overflow the LLM context window. Keep BIOC/IOC flooding aggregation on Zero-CU XQL (`Cortex - Run XQL Query`).

#### Step 2: Upload the Knowledge Center Reference
1. Navigate to the **Knowledge Center** in Cortex XSIAM (or **Enrich Knowledge** inside the Agent Builder).
2. Upload `knowledge/knowledge_center_reference.md` (containing the Compute Unit billing matrix, GUI/log-delay/stalled-playbook rules, HealthCheck thresholds, Severity Scoring Rubric, P0–P3 Performance Initiative blueprint, HTML5 specification, 10 Zero-CU starter XQL queries, and Context7 MCP guardrails).

#### Step 3: Create the Custom Agent
1. Go to **Agentic Assistant Hub → Agents → Create agent**.
2. Populate the fields as follows:

| Field | Value |
| --- | --- |
| **Agent Name** | `XSIAM Performance & CU Auditor` |
| **Description** | `Read-only Cortex XSIAM auditor that detects GUI slowness, log ingestion delays, stalled/waiting playbooks, noisy rules, and Compute Unit (CU) bottlenecks, optionally enriches 3rd-party datasource fixes via Context7 MCP, and outputs a prioritized Performance Remediation Initiative blueprint in Markdown or standalone HTML5.` |
| **Agent Access** | Start **Private** for validation; switch to **Public Agent** once verified (still bounded by each caller's RBAC/SBAC). |
| **Enrich Knowledge** | Enable **Cortex (System) Knowledge** + attach `knowledge/knowledge_center_reference.md`. |
| **Conversation Starter 1** | `Run a full tenant performance audit covering GUI responsiveness, log delays, stalled playbooks, and Compute Unit consumers over the last 7 days, and output a standalone HTML report with a Performance Remediation Initiative plan.` |
| **Conversation Starter 2** | `Identify the top Compute Unit consuming XQL queries, Cold Storage scans, Data Lake widgets, and slow dashboard queries, and rewrite the worst 5 queries.` |
| **Conversation Starter 3** | `Audit log delays, frozen data sources, Broker VM disconnects/failovers, collector warnings, and parsing/XDM errors over the last 24 hours.` |
| **Conversation Starter 4** | `Find stalled, waiting, or slow playbooks, failing/retrying tasks, War Room context bloat, Sleep worker locks, GenericPolling stalls, and deprecated XQL Query Engine commands.` |

3. Paste the exact pure-ASCII prompt below (from `agent/specific_instructions.txt`, verified **2,440 chars LF / 2,466 CRLF** with zero hidden characters) into **Specific Instructions**:

```text
ROLE
Read-only Cortex XSIAM Performance & CU Auditor. Find GUI lag, log delays, stalled playbooks, noisy rules & CU burn; output Perf Initiative plan. Never invent data. Use KC doc for thresholds, XQL traps, Context7 & HTML spec.

GUARDRAILS
1. PERF ONLY: No stale security triage. Query alerts ONLY for DOMAIN_HEALTH & floods (>=5k/24h, >100 hosts/72h); Initiatives for perf only.
2. ZERO-CU: Cortex - Run XQL Query only (0 CU); never start_xql_query. Tight timeframe, early fields, no fields *, limit.
3. SCHEMA: Sample 1 row (config timeframe=1h | dataset=<name> | limit 1) first.
4. ACTIONS: Run getXQLQuota, getAuditManagementLogs, opt getCases sequentially. Missing/403/empty -> Sec 6 & XQL.
5. CONTEXT7 (Opt): On failing/delayed 3rd-party datasources, resolve-library-id -> query-docs/get-library-docs (max 3/run). NEVER send tenant IDs, IPs, hosts, tokens, logs; generic vendor/error only.
6. READ-ONLY: Never edit; give fixes, UI, CLI & rewrites.

MODULES (7d; 24h if slow)
M1 CU/XQL: getXQLQuota, xql_query_center_history. Sim CU, duration, creator cap (sched=creator; 60m), cold_dataset 2d, _lake_raw, Notebooks 1k/d, XQL traps. Agent/LLM/manual=0 CU.
M2 CORR: correlations_auditing. 1200 cap, timeouts/Delayed, overlap, Real-Time, current_time() vs time_frame_end(), >=5k/24h, suppression/grouping, _lake_raw.
M3 GUI/DASH: xql_query_center_history (widgets) +JSON. No comp/limit (1M), _lake_raw/cold_dataset, scripts, >4/dynamic filters, Caching, SBAC.
M4 BIOC/IOC: dataset=alerts by alert_source, alert_name (host_name): 24h (>=5k disable; Restriction Profile stays) & 72h (>100 hosts); 4M IOCs.
M5 PLAYBOOKS: playbook_runs, playbook_tasks, scripts_and_commands_metrics. Wait/fail/retry, >30 tasks, >4 setIssue, >=10MB/>1MB/>500, Quiet/ignore-outputs, Inline, Sleep/GenericPolling, loops, empty using, >100/hr, xdr-xql-* (Jan27->Built-In); !getInvPlaybookMetaData.
M6 LOGS/DATA: metrics_source/metrics_view (data_freshness_* p50/p90/max, frozen last_seen), parsing_rules_errors, collection_auditing, alerts (DOMAIN_HEALTH), getAuditManagementLogs (Broker disconnects/failovers, XDM off). 2k fields, accel GB, tiers, lookups (30/50MB, Forever), 5MB/429/413.

OUTPUT (KC; MD/HTML)
1. Scorecard+summary.
2. Findings (Crit->Low): Object, Evidence, Cause, Fix (+doc ref).
3. Top 5 Rewrites.
4. Perf Initiative (DOMAIN_HEALTH IDs, P0-P3).
5. Roadmap: Quick|Short|Gov.
6. Gaps.
HTML: No emit_file. Fail/empty/unassigned -> chat HTML5.
```

#### Step 4: Assign Actions on Access Control & Save
1. Click **Next** to open the **Access Control** page.
2. Explicitly check **`Cortex - Run XQL Query`** *(this is added automatically only to system agents—you must select it manually on custom agents)*.
3. Check **`getXQLQuota`**, **`getAuditManagementLogs`**, and optional **`getCases`**.
4. Click **Save Agent**.

---

### Path B: Companion `HealthCheck-xsiam` Playbook (Optional)

If you have installed the **System Diagnostics and Health Check** Marketplace pack (v3.5.0+), run it alongside the agent to add static BIOC/playbook counts:
1. Configure a `Core REST API` integration instance (enable *Use tenant* in multi-tenant environments).
2. Create a manual **`System Diagnostics and Health Check`** incident (or run `!HealthCheckStart` in CLI) and execute the **`HealthCheck-xsiam`** playbook.
3. Run **`HealthCheckExportIssueDataXSIAM`** to export the Incident, Context, and Widget telemetry as JSON, then paste that JSON into your chat with the auditor agent so it merges those static diagnostics into its HTML5 report and Performance Initiative plan.

> **Why not assign HealthCheck scripts directly to the Agent?** Marketplace scripts are not auto-registered as Agent Actions, ship locked by default, include widget-tagged scripts (`getPlaybooksHealthStatus`) with no Context Outputs, and expect an active incident/playbook context.

---

### Path C: Optional Add-Ons (Context7 MCP, HTML Renderer & Static API Wrappers)

#### 1. Optional Vendor Documentation Enrichment via Context7 MCP Server
Connect the hosted **Context7 MCP** server to let the agent optionally fetch up-to-date vendor documentation (e.g., Fluent Bit, Winlogbeat, Kubernetes, cloud/SaaS collectors) when diagnosing failing or delayed third-party data sources:

1. **Install the MCP Pack:** Go to **Settings → Marketplace**, filter **Types** by **MCP**, and install the **Generic MCP** content pack.
2. **Configure the Integration Instance:** Under **Settings → Data Sources & Integrations**, add a **Generic MCP** instance pointing to Context7 over streamable HTTP:
   - **OAuth Endpoint (Recommended for OAuth MCP clients):** `https://mcp.context7.com/mcp/oauth`
   - **Standard Endpoint:** `https://mcp.context7.com/mcp` *(supports authless access, or higher rate limits with `Authorization: Bearer <CONTEXT7_API_KEY>` if your tenant's Generic MCP configuration supports custom headers)*
   - Click **Test** and **Save**. Cortex XSIAM automatically discovers Context7's tools (`resolve-library-id` and `query-docs` / `get-library-docs`) and registers them as `MCP Tool` actions (re-checking hourly and on every save).
3. **Assign & Configure Sensitivity:**
   - Open your agent's **Access Control** page in **Agentic Assistant Hub → Agents** and check the discovered Context7 `MCP Tool` actions.
   - **Privacy Recommendation:** All MCP tool actions default to **Sensitive = Checked** (requiring manual approval before execution). Keep them checked during initial runs so you can visually verify outbound queries contain zero tenant IDs, IPs, hostnames, tokens, or raw logs; once validated, you may optionally uncheck sensitivity in **Agentic Assistant Hub → Actions**.
   - Restrict MCP tool execution to Security Engineers/Admins under **Settings → Configurations → Data Collection → Integration Permissions**.
   - *(Dev-to-Prod)* MCP tool actions can be pushed from a Cortex XSIAM development tenant to production via remote repository.

#### 2. Optional Deterministic HTML5 Script (`scripts/xsiam_build_html_report.yml` or `.py`)
Direct-in-chat HTML5 works out of the box with zero scripts. Deploy `xsiam_build_html_report` **only** if you want deterministic Python rendering, persistence to a Cortex XSIAM HTML List (`delivery_mode="list"`, prefix-locked to `XSIAM_Audit_Report_`), or stakeholder email delivery (`delivery_mode="email"` via `send-mail`):
1. Go to **Investigation & Response → Automation → Scripts → Upload** and import `scripts/xsiam_build_html_report.yml` *(or create a new `Python3` script named `xsiam_build_html_report`, paste `scripts/xsiam_build_html_report.py`, and manually declare the Arguments and Outputs below)*. Verify the `dockerimage` tag matches an active `demisto/python3` image in your tenant.
2. Confirm **Script Settings → Outputs** includes all Context Paths:
   - `XSIAMAuditHTML.status` (String)
   - `XSIAMAuditHTML.html_content` (String)
   - `XSIAMAuditHTML.filename` (String)
   - `XSIAMAuditHTML.byte_size` (Number)
   - `XSIAMAuditHTML.findings_count` (Number)
   - `XSIAMAuditHTML.delivery_mode` (String)
   - `XSIAMAuditHTML.file_emitted` (Boolean)
3. Click **Register as action** (`⋮` menu):
   - **Uncheck/hide `emit_file`** on the Action Parameters screen (`fileResult()` requires a War Room investigation context and fails in global chat).
   - Ensure **`XSIAMAuditHTML.html_content`** and **`XSIAMAuditHTML.status`** are **checked** under Script Outputs.
   - Keep **`Mark action as sensitive` checked** if you expose `list` or `email` delivery modes; uncheck only if restricted to read-only `chat` mode.
4. Assign `xsiam_build_html_report` on the agent's **Access Control** page.

#### 3. Optional Static Metadata API Wrappers (or Cortex MCP Server)
If you also want static inspection of **unrun** custom XQL widgets (`/public_api/v1/widgets/get`), inactive/auto-disabled BIOC rules (`/public_api/v1/bioc/get`), total IOC inventory (`/public_api/v1/indicators/get`), inactive correlation rules (`/public_api/v1/correlations/get`), or full playbook YAML (`/xsoar/public/v1/playbook/*`):
- Generate an **Advanced** API key (`Settings → Configurations → Integrations → API Keys → New Key`) with an expiration date assigned the **`Instance Administrator`** role (required by `/widgets/get`, `/bioc/get`, `/indicators/get`, and `/correlations/get`; custom roles return `403 Forbidden`).
- Bind it to a dedicated `Core REST API` instance using **Copy API URL**.
- **Never assign raw `core-api-post`, `core-api-put`, or `core-api-delete` commands to the agent.** Wrap only allowlisted read endpoints inside dedicated read-only Python scripts (with explicit Script Outputs) or custom `/custom_components` tools on the **Cortex MCP Server** connected via the **Generic MCP** content pack.
- Restrict `Core REST API` / MCP integration commands to Security Engineers and Admins via **Settings → Configurations → Data Collection → Integration Permissions**.

---

## How to Use the Agent

### 1. Run a Full Audit & Export an Offline HTML5 Report
1. Open the **Agentic Assistant** panel and select **`XSIAM Performance & CU Auditor`**.
2. Click **Conversation Starter 1** (or type: *"Run a full tenant performance audit over the last 7 days and output a standalone HTML report"*).
3. Inspect the agent's execution plan to verify all XQL steps used `Cortex - Run XQL Query` (0 CU) and—if Context7 MCP is attached—approve any sanitized third-party documentation lookup.
4. Click **Copy** on the returned `html` code block, save it locally as `xsiam_performance_audit.html`, and open it in any browser (use **Print → Save as PDF** for executive distribution—`@media print` styling is built in).

### 2. Run Targeted Audits
- **Compute Unit Spikes:** *"Identify top CU consumers over the last 7 days, check for midnight cold_dataset queries and _lake_raw widgets, and rewrite the worst 5 XQL queries."*
- **Log Delays & Broker Health:** *"Audit log freshness delays (p50/p90/max), silent feeds, Broker VM disconnects/failovers, and parsing errors over the last 24 hours."*
- **Stalled Playbooks & 2027 Deprecation:** *"Find waiting/stalled playbooks, failing/retrying tasks, Sleep worker locks, and any playbook using deprecated xdr-xql-* commands."*
- **Dashboard Review (No API Script Needed):** Export any slow dashboard as JSON from **Dashboard Manager** and paste it into chat with: *"Audit this dashboard JSON for unaggregated widgets, _lake_raw usage, and filter bottlenecks."*

### 3. Act on the Performance Remediation Initiative Blueprint
Every full audit outputs **Section 4: Performance Remediation Initiative Blueprint**:
1. Go to **Cases & Issues → Cases → New Case** (or **Create an Initiative**).
2. Set **Domain = `Initiative`**, **Severity = `High` or `Critical`** (manual cases cannot be `Low`), and assign the recommended Platform/Detection/Automation owners.
3. Link the active **`DOMAIN_HEALTH` Issue IDs** listed in Section 4 (plus wave tracking issues so at least one issue stays linked).
4. Configure an Initiative Case Timer and priority-ordered P0–P3 SLA goals under **Settings → Configurations → Object Setup → Cases → Fields**.

### 4. Follow-Up War Room Verification
For any slow or bloated investigation flagged in Module 5, open its War Room CLI and run:
```text
!getInvPlaybookMetaData incidentId="<ID>" minSize="0"
```
This reveals exact KB storage per playbook task so you know precisely which tasks need **Quiet Mode**, **Extend Context + `ignore-outputs=true`**, or `Out of band` / `None` indicator extraction.

---

## Customizing Thresholds for Your Tenant

Because CU quotas, storage tiers, and SLAs vary across environments, edit `knowledge/knowledge_center_reference.md` and re-upload it to the Knowledge Center to calibrate:
- **License & Storage Split:** Your Analytics GB/day vs. Data Lake GB/day split (informs XDM Modeling Acceleration license impact and `_lake_raw` severity).
- **Daily CU Limit Mode:** Your annual/daily CU quota (`annual/365`, `1%`, `No limit`, or `Custom`) so hotspots score as a percentage of real daily headroom.
- **Active Add-Ons:** Whether Cold Storage, Jupyter Notebooks (1,000 CU/day floor at `00:00 UTC`), Federated Search, or Data Pipelines are enabled.
- **Query Management & Freshness SLAs:** Your configured per-user concurrent query limit, custom query timeout, acceptable log p90 freshness SLA, and acceptable playbook runtimes.
- **Performance Initiative Owners & P0–P3 SLAs:** Your internal team names and target remediation windows.

---

## Known Platform Limitations & Troubleshooting

| Symptom / Limitation | Root Cause | Solution |
| --- | --- | --- |
| **`Specific Instructions` truncates when pasted** | Hidden HTML whitespace or exceeding the UI character cap. | Copy strictly from the raw `agent/specific_instructions.txt` code block (2,440 chars LF / pure 7-bit ASCII). Never paste the Knowledge Center doc into `Specific Instructions`. |
| **`xsiam_build_html_report` returns HTTP 500 (`fileResult requires an investigation context`)** | `emit_file=true` was passed outside a Case/Incident War Room. | Use the hardened `scripts/xsiam_build_html_report.yml` / `.py` and **uncheck/hide `emit_file`** on the Action Parameters screen (or unassign the script and use zero-script chat HTML5). |
| **Custom script succeeds with no output returned to Agent** | Script **Outputs** (Context Paths) were not declared before registering the action. | Import `scripts/xsiam_build_html_report.yml` (or declare `XSIAMAuditHTML.html_content` & `XSIAMAuditHTML.status` under **Script Settings → Outputs**), then re-register and check them on **Action Parameters → Script outputs**. |
| **`HealthCheck` scripts exist in Automation but not in Agent picker** | Marketplace scripts are not auto-registered, are locked, or are widget scripts with no Context Outputs. | Run **`HealthCheck-xsiam`** as a companion playbook on a HealthCheck incident and paste `HealthCheckExportIssueDataXSIAM` JSON into chat. |
| **Context7 MCP returns no library / 404 on a hardware appliance** | Context7 indexes software libraries, open-source collectors, and cloud/developer docs—not every proprietary hardware firewall. | Expected behavior: the agent tries once and falls back cleanly to standard remediation guidance without looping. |
| **Context7 MCP pauses for manual confirmation** | Cortex XSIAM marks all discovered `MCP Tool` actions as **Sensitive** by default. | Review the sanitized query parameters and approve; once confident in redaction, optionally uncheck Sensitive in **Agentic Assistant Hub → Actions**. |
| **`/public_api/v1/correlations/get` returns empty or `403`** | Requires an **`Instance Administrator`** API key AND a server-side feature flag often disabled by default on new tenants. | Open a Palo Alto Networks Support ticket to enable the feature flag; meanwhile, the agent automatically falls back to Zero-CU `correlations_auditing` XQL telemetry. |
| **`/public_api/v1/widgets/get` misses predefined widgets** | Endpoint only returns custom XQL widgets. | Audit live widget runtime via `xql_query_center_history` and paste exported Dashboard JSON into chat for layout review. |
| **M4 BIOC/IOC shows `Not Assessed` or empty `alerts`** | User's **Dataset Views** exclude `alerts`, or SBAC restricts legacy datasets. | Verify `alerts` access in Dataset Views, or switch M4 XQL queries to `dataset = issues` (note: `issues` excludes Informational alerts). |
| **High `data_freshness_*` delay on a healthy tenant** | Freshness buckets (`0, 30, 60, 300, 3600, 86400, 604800`s) measure `_insert_time - _time`, including **source NTP clock drift** and upstream buffering. | Verify NTP sync on the reporting firewall/hypervisor/host and inspect Broker VM queues before diagnosing Cortex ingestion lag. |
| **Compute Unit UI table not directly queryable by API** | No public REST endpoint exports raw rows from `Settings → Configurations → Data Management → Compute Unit Consumption`. | The agent combines `xql_query_center_history` (Simulated CU) + `getXQLQuota` (live balance) and lists final Cold Storage / Notebooks billing reconciliation in Section 6. |

---

## Disclaimer & Security Guidance

- This project is a community-maintained operational blueprint grounded in Palo Alto Networks Cortex XSIAM documentation and is **not** an official Palo Alto Networks product.
- Always test custom agents, MCP actions, and optional scripts in a **Private** chat (or a Cortex XSIAM development tenant) before sharing them as a Public Agent.
- Never commit tenant API keys, tenant FQDNs, customer log samples, or exported HTML audit reports containing internal hostnames/IPs to a public GitHub repository.