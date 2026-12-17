import html
import json
import re
from datetime import datetime, timezone


SEV_COLORS = {
    "CRITICAL": "#b91c1c",
    "P0": "#b91c1c",
    "HIGH": "#c2410c",
    "P1": "#c2410c",
    "MEDIUM": "#b45309",
    "P2": "#b45309",
    "WATCH": "#b45309",
    "LOW": "#1d4ed8",
    "P3": "#1d4ed8",
    "INFO": "#475569",
    "HEALTHY": "#15803d",
    "NOT ASSESSED": "#6b21a8",
    "LIMITED VISIBILITY": "#6b21a8",
    "UNKNOWN": "#6b21a8",
}


def esc(value) -> str:
    return html.escape(str(value if value is not None else ""), quote=True)


def badge(label: str) -> str:
    key = str(label or "INFO").strip().upper()
    bg = SEV_COLORS.get(key, "#475569")
    return f'<span class="badge" style="background:{bg};">{esc(label or "INFO")}</span>'


def format_sla_config(sla_cfg) -> str:
    if isinstance(sla_cfg, dict):
        return " | ".join(f"{k}: {v}" for k, v in sla_cfg.items())
    if isinstance(sla_cfg, list):
        return " | ".join(str(x) for x in sla_cfg)
    return str(sla_cfg or "Create Initiative Timer + priority-ordered P0-P3 SLA goals")


def render_html_report(data: dict) -> str:
    title = esc(data.get("title") or "Cortex XSIAM Tenant Performance & Compute Unit Audit")
    tenant = esc(data.get("tenant_name") or data.get("tenant") or "Cortex XSIAM Tenant")
    window = esc(data.get("audit_window") or "Last 7 Days")
    generated = esc(
        data.get("generated_at")
        or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    )
    summary = esc(
        data.get("executive_summary")
        or data.get("executive_takeaway")
        or "No summary provided."
    )
    cu = data.get("cu_quota") or {}
    findings = data.get("findings") or []
    init_bp = data.get("performance_initiative") or {}
    waves = init_bp.get("waves") or []

    kpis_list = data.get("kpis")
    if isinstance(kpis_list, list) and kpis_list:
        kpis_html = "".join(
            "<div class='kpi'>"
            f"<div class='lbl'>{esc(k.get('label'))}</div>"
            f"<div class='val'>{esc(k.get('value'))}</div>"
            + (f"<div style='margin-top:6px'>{badge(k.get('status'))}</div>" if k.get("status") else "")
            + "</div>"
            for k in kpis_list if isinstance(k, dict)
        )
    else:
        kpis_html = (
            f"<div class='kpi'><div class='lbl'>CU Used / Quota</div><div class='val'>{esc(cu.get('used', 'N/A'))} / {esc(cu.get('total', 'N/A'))}</div></div>"
            f"<div class='kpi'><div class='lbl'>CU Remaining</div><div class='val'>{esc(cu.get('remaining', 'N/A'))}</div></div>"
            f"<div class='kpi'><div class='lbl'>Parallel XQL API</div><div class='val'>{esc(cu.get('parallel', 'N/A'))}</div></div>"
            f"<div class='kpi'><div class='lbl'>Performance Findings</div><div class='val'>{len(findings)}</div></div>"
        )

    scorecard_rows = "".join(
        "<tr>"
        f"<td><strong>{esc(r.get('domain'))}</strong></td>"
        f"<td>{badge(r.get('status'))}</td>"
        f"<td>{esc(r.get('impact'))}</td>"
        f"<td>{esc(r.get('key_metric'))}</td>"
        f"<td>{esc(r.get('top_action'))}</td>"
        "</tr>"
        for r in (data.get("scorecard") or []) if isinstance(r, dict)
    )

    findings_html = "".join(
        "<div class='card'>"
        "<div class='card-hdr'>"
        f"<h3>{esc(f.get('id'))}: {esc(f.get('title'))}</h3>"
        f"<div>{badge(f.get('severity'))} "
        f"<span class='tag'>{esc(f.get('impact'))}</span></div>"
        "</div>"
        f"<p><strong>Affected Object(s):</strong> {esc(f.get('affected'))}</p>"
        f"<p><strong>Evidence:</strong> {esc(f.get('evidence'))}</p>"
        f"<p><strong>Performance / CU Cause:</strong> {esc(f.get('root_cause'))}</p>"
        f"<p><strong>Remediation:</strong> {esc(f.get('remediation'))}</p>"
        + (f"<p><strong>Vendor Documentation Ref:</strong> {esc(f.get('doc_ref'))}</p>" if f.get("doc_ref") else "")
        + "</div>"
        for f in findings if isinstance(f, dict)
    ) or "<div class='card'><p>No tenant performance or Compute Unit bottlenecks recorded in this audit window.</p></div>"

    rewrites_html = "".join(
        "<div class='card'>"
        f"<h4>{esc(rw.get('name'))}</h4>"
        "<div class='grid2'>"
        f"<div><strong>Original XQL</strong><pre>{esc(rw.get('original_xql'))}</pre></div>"
        f"<div><strong>Optimized XQL</strong><pre>{esc(rw.get('optimized_xql'))}</pre></div>"
        "</div>"
        f"<p><strong>Optimizations Applied:</strong> {esc(rw.get('notes'))}</p>"
        "</div>"
        for rw in (data.get("xql_rewrites") or []) if isinstance(rw, dict)
    ) or "<div class='card'><p>No XQL rewrites required.</p></div>"

    sla_map = init_bp.get("sla_config") if isinstance(init_bp.get("sla_config"), dict) else {}
    wave_rows = []
    for w in waves:
        if not isinstance(w, dict):
            continue
        prio = str(w.get("priority") or w.get("wave") or "P2")
        target_sla = w.get("target_sla") or sla_map.get(prio) or "Per SLA tier"
        owner = w.get("owner") or init_bp.get("owner_team") or "Platform Engineering"
        items = w.get("items")
        workstream = "; ".join(str(x) for x in items) if isinstance(items, list) else str(w.get("workstream") or "")
        exit_c = w.get("exit_criteria") or "Verified via follow-up zero-CU audit"
        wave_rows.append(
            "<tr>"
            f"<td>{badge(prio)}</td>"
            f"<td>{esc(target_sla)}</td>"
            f"<td>{esc(owner)}</td>"
            f"<td>{esc(workstream)}</td>"
            f"<td>{esc(exit_c)}</td>"
            "</tr>"
        )
    linked_ids = ", ".join(esc(x) for x in (init_bp.get("linked_health_issue_ids") or [])) or "None observed (create tracking issue)"
    initiative_html = (
        "<div class='card'>"
        f"<h4>{esc(init_bp.get('initiative_name', 'XSIAM Tenant Performance & CU Optimization Initiative'))}</h4>"
        f"<p><strong>Domain:</strong> Initiative | <strong>Severity:</strong> {badge(init_bp.get('severity', 'High'))} "
        f"| <strong>Owner / Team:</strong> {esc(init_bp.get('owner_team', 'XSIAM Platform Engineering'))}</p>"
        f"<p><strong>Linked DOMAIN_HEALTH Issue IDs:</strong> {linked_ids}</p>"
        f"<p><strong>Recommended Timer / SLA Setup:</strong> {esc(format_sla_config(init_bp.get('sla_config')))}</p>"
        "</div>"
        + (
            "<table><thead><tr><th>Priority</th><th>Target SLA</th><th>Owner</th>"
            "<th>Performance Remediation Workstream</th><th>Verification / Exit Criteria</th></tr></thead>"
            f"<tbody>{''.join(wave_rows)}</tbody></table>"
            if wave_rows
            else ""
        )
    )

    roadmap = data.get("roadmap") or {}
    roadmap_html = "".join(
        f"<div><h4>{esc(rtitle)}</h4><ul>"
        + (
            "".join(f"<li>{esc(item)}</li>" for item in (roadmap.get(key) or []))
            or "<li>None identified.</li>"
        )
        + "</ul></div>"
        for rtitle, key in [
            ("Quick Wins (<30 min)", "quick_wins"),
            ("Short-Term (1-7 days)", "short_term"),
            ("Governance (Ongoing)", "governance"),
        ]
    )

    gaps_html = (
        "".join(f"<li>{esc(g)}</li>" for g in (data.get("visibility_gaps") or []))
        or "<li>No API or dataset visibility gaps encountered.</li>"
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} - {tenant}</title>
<style>
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;margin:0;background:#f8fafc;color:#0f172a;line-height:1.5}}
.wrap{{max-width:1140px;margin:24px auto;padding:0 20px}}
.hdr{{background:#0f172a;color:#fff;padding:24px;border-radius:10px;margin-bottom:20px}}
.hdr h1{{margin:0 0 6px;font-size:22px}}.meta{{font-size:13px;color:#cbd5e1}}
.kpis{{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin:16px 0}}
.kpi{{background:#fff;border:1px solid #e2e8f0;border-radius:8px;padding:14px}}
.kpi .lbl{{font-size:12px;color:#64748b;text-transform:uppercase}}.kpi .val{{font-size:20px;font-weight:700;margin-top:4px}}
table{{width:100%;border-collapse:collapse;background:#fff;border-radius:8px;overflow:hidden;margin:12px 0;font-size:14px}}
th,td{{padding:10px 12px;border-bottom:1px solid #e2e8f0;text-align:left;vertical-align:top}}
th{{background:#f1f5f9;font-weight:600}}
.badge{{display:inline-block;padding:2px 8px;border-radius:999px;color:#fff;font-size:11px;font-weight:700}}
.tag{{display:inline-block;padding:2px 8px;border-radius:999px;background:#e2e8f0;color:#334155;font-size:11px;font-weight:600}}
.card{{background:#fff;border:1px solid #e2e8f0;border-radius:8px;padding:16px;margin:12px 0;page-break-inside:avoid}}
.card-hdr{{display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap}}
.card-hdr h3,.card h4{{margin:0 0 8px;font-size:16px}}
.grid2{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}
.grid3{{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:12px}}
pre{{background:#0f172a;color:#e2e8f0;padding:12px;border-radius:6px;overflow-x:auto;font-size:12px;white-space:pre-wrap;word-break:break-word}}
@media print{{body{{background:#fff}}.hdr{{background:#1e293b!important;-webkit-print-color-adjust:exact;print-color-adjust:exact}}}}
@media (max-width:768px){{.grid2{{grid-template-columns:1fr}}}}
</style>
</head>
<body><div class="wrap">
<div class="hdr"><h1>{title}</h1>
<div class="meta">Tenant: {tenant} | Window: {window} | Generated: {generated}</div></div>
<div class="kpis">{kpis_html}</div>
<div class="card"><strong>Executive Takeaway:</strong> {summary}</div>
<h2>1. Executive Health Scorecard</h2>
<table><thead><tr><th>Domain</th><th>Status</th><th>Impact</th><th>Key Metric</th><th>Top Priority Action</th></tr></thead><tbody>{scorecard_rows}</tbody></table>
<h2>2. Top Findings &amp; Root-Cause Evidence</h2>{findings_html}
<h2>3. Ready-to-Apply XQL Rewrites</h2>{rewrites_html}
<h2>4. Performance Remediation Initiative Blueprint</h2>{initiative_html}
<h2>5. Prioritized Remediation Roadmap</h2><div class="card grid3">{roadmap_html}</div>
<h2>6. Visibility Gaps &amp; Manual Verification Checklist</h2><div class="card"><ul>{gaps_html}</ul></div>
</div></body></html>"""


def main():
    try:
        args = demisto.args()
        raw_json = args.get("report_json")
        if not raw_json:
            return_error("Missing required argument: report_json")
        if isinstance(raw_json, str):
            cleaned = raw_json.strip()
            if cleaned.startswith("```"):
                cleaned = re.sub(
                    r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE
                ).strip()
            report_data = json.loads(cleaned)
        else:
            report_data = raw_json

        delivery_mode = (args.get("delivery_mode") or "chat").strip().lower()
        emit_file = str(args.get("emit_file", "false")).strip().lower() == "true"
        html_doc = render_html_report(report_data)

        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%MUTC")
        filename = f"xsiam_audit_report_{stamp}.html"
        metadata = {
            "status": "ok",
            "filename": filename,
            "byte_size": len(html_doc.encode("utf-8")),
            "findings_count": len(report_data.get("findings") or []),
            "delivery_mode": delivery_mode,
            "file_emitted": False,
        }

        if emit_file:
            try:
                inv = demisto.investigation() or {}
                if inv.get("id"):
                    return_results(fileResult(filename, html_doc))
                    metadata["file_emitted"] = True
            except Exception:
                metadata["file_emitted"] = False

        if delivery_mode == "list":
            raw_name = (args.get("list_name") or f"XSIAM_Audit_Report_{stamp}").strip()
            safe_name = re.sub(r"[^A-Za-z0-9_-]", "_", raw_name)
            if not safe_name.startswith("XSIAM_Audit_Report_"):
                safe_name = f"XSIAM_Audit_Report_{safe_name}"
            res = demisto.executeCommand(
                "createList", {"listName": safe_name, "listData": html_doc}
            )
            if is_error(res):
                return_error(f"Failed saving HTML report to list {safe_name}: {get_error(res)}")
            metadata["list_name"] = safe_name
            return_results(
                CommandResults(
                    outputs_prefix="XSIAMAuditHTML",
                    outputs=metadata,
                    readable_output=f"Saved HTML report ({metadata['byte_size']} bytes) to List `{safe_name}`.",
                )
            )
            return

        if delivery_mode == "email":
            email_to = (args.get("email_to") or "").strip()
            if not email_to:
                return_error("delivery_mode='email' requires the email_to argument.")
            mail_args = {
                "to": email_to,
                "subject": f"Cortex XSIAM Audit - {report_data.get('tenant_name') or report_data.get('tenant') or 'Tenant'}",
                "htmlBody": html_doc,
            }
            mail_instance = (args.get("mail_instance") or "").strip()
            if mail_instance:
                mail_args["using"] = mail_instance
            if str(args.get("attach_transient", "false")).strip().lower() == "true":
                mail_args["transientFile"] = filename
                mail_args["transientFileContent"] = html_doc
            res = demisto.executeCommand("send-mail", mail_args)
            if is_error(res):
                return_error(f"Failed emailing HTML report: {get_error(res)}")
            metadata["email_to"] = email_to
            return_results(
                CommandResults(
                    outputs_prefix="XSIAMAuditHTML",
                    outputs=metadata,
                    readable_output=f"Emailed HTML report ({metadata['byte_size']} bytes) to `{email_to}`.",
                )
            )
            return

        chat_outputs = dict(metadata)
        chat_outputs["html_content"] = html_doc
        return_results(
            CommandResults(
                outputs_prefix="XSIAMAuditHTML",
                outputs=chat_outputs,
                readable_output=f"```html\n{html_doc}\n```",
            )
        )
    except Exception as exc:
        return_error(f"xsiam_build_html_report failed: {str(exc)}")


if __name__ in ("__main__", "__builtin__", "builtins"):
    main()