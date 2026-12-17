// ============================================================================
// Cortex XSIAM Zero-CU Performance, Log Latency & CU Diagnostic Queries
// Execute via "Cortex - Run XQL Query" (0 CU) or manual XQL Search.
// Always run a 1-row schema check first on release-dependent system datasets.
// ============================================================================

// 1. Schema Check (Swap dataset name before aggregating)
config timeframe = 1h
| dataset = xql_query_center_history
| limit 1

// 2. Failing or Retrying Correlation Rules (Last 7 Days)
config timeframe = 7d
| dataset = correlations_auditing
| filter status = "Error" or retry_attempts > 0
| fields _time, rule_id, name, status, failure_reason, retry_attempts, schedule, time_frame, suppression_status, dataset
| comp count() as error_count, max(retry_attempts) as max_retries, latest(failure_reason) as last_error, latest(schedule) as schedule, latest(time_frame) as timeframe by rule_id, name
| sort desc error_count
| limit 50

// 3. Stalled/Waiting, Failing & Slowest Playbook Runs (Last 7 Days)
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

// 4. Playbook Task Failure / Retry Hotspots (Last 7 Days)
config timeframe = 7d
| dataset = playbook_tasks
| fields task_playbook_id
| comp count() as failed_or_retried_tasks by task_playbook_id
| sort desc failed_or_retried_tasks
| limit 50

// 5. Active Platform Health Issues ONLY (DOMAIN_HEALTH)
config timeframe = 7d
| dataset = alerts
| filter alert_domain = "DOMAIN_HEALTH"
| fields _time, alert_id, alert_name, alert_type, alert_source, severity, description, playbook, resolution_status
| comp count() as issue_count, values(alert_id) as sample_ids, latest(description) as latest_desc by alert_name, alert_type, severity
| sort desc issue_count
| limit 50

// 6. Log Delays, Freshness Buckets & Frozen Data Sources (Last 24 Hours)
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

// 7. Collector Connectivity Warnings & Errors (Last 24 Hours)
config timeframe = 24h
| dataset = collection_auditing
| filter classification != "Info"
| fields _time, collector_type, classification
| comp count() as status_events by collector_type, classification
| sort desc status_events
| limit 50

// 8. Parsing & Data Modeling Error Hotspots (Last 24 Hours)
config timeframe = 24h
| dataset = parsing_rules_errors
| fields _time, TARGET_DATASET, ERROR_CATEGORY, ERROR_MESSAGE, RULE_TYPE, INGEST_NULL, NO_HIT
| comp count() as err_count, latest(ERROR_MESSAGE) as sample_error by TARGET_DATASET, ERROR_CATEGORY, RULE_TYPE
| sort desc err_count
| limit 50

// 9. BIOC, IOC & Rule Flooding (24h >= 5,000 hits -> anti-flooding auto-disable risk)
// Verify host_name via 1-row sample (config timeframe = 1h | dataset = alerts | limit 1)
config timeframe = 24h
| dataset = alerts
| filter alert_domain != "DOMAIN_HEALTH" or alert_domain = null
| fields _time, alert_source, alert_name, severity, host_name
| comp count() as hits_24h, count_distinct(host_name) as hosts_24h, latest(severity) as severity by alert_source, alert_name
| sort desc hits_24h
| limit 50

// 10. BIOC / IOC 72-Hour Endpoint Spread (> 100 distinct hosts -> PROCESS SHA256 auto-exception)
config timeframe = 72h
| dataset = alerts
| filter alert_domain != "DOMAIN_HEALTH" or alert_domain = null
| fields _time, alert_source, alert_name, host_name
| comp count() as hits_72h, count_distinct(host_name) as distinct_hosts_72h by alert_source, alert_name
| filter distinct_hosts_72h >= 50 or hits_72h >= 1000
| sort desc distinct_hosts_72h, hits_72h
| limit 50