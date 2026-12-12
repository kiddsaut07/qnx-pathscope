import html
import json
from pathlib import Path


def to_json(result: dict) -> str:
    return json.dumps(result, indent=2, ensure_ascii=False) + "\n"


def render_terminal(result: dict) -> str:
    resolution = result["resolution"]
    selected = resolution["selected"]
    lines = ["QNX PATHSPACE ANALYSIS", "", f"Requested path:\n  {resolution['requested_path']}", "", "Candidate registrations:"]
    candidates = resolution["candidates"]
    if not candidates:
        lines.append("  none")
    for candidate in candidates:
        lines.append(f"  {candidate['path']}")
        lines.append(f"  Manager: {candidate['manager']}")
        lines.append(f"  Source: {candidate['source']}")
        lines.append(f"  Evidence: {candidate.get('evidence', 'UNKNOWN')}")
    lines += ["", "Resolution:"]
    if selected:
        lines.append(f"  Status: {resolution['status']}")
        lines.append(f"  Likely candidate: {selected['manager']}")
        lines.append(f"  Candidate evidence: {selected.get('evidence', 'UNKNOWN')}")
    else:
        lines.append("  Status: not resolved")
    lines.append("  Guarantee: none; live server response or target validation is required")
    lines.append(f"  Reason: {resolution['reason']}")
    lines.append(f"  Normalization: {resolution.get('normalization', 'unchanged')}")
    lines.append("  Unknown: " + ", ".join(resolution["unknowns"]))

    conflicts = result.get("conflicts", [])
    if conflicts:
        lines += ["", "Conflicts:"]
        for conflict in conflicts:
            lines.append(f"  - {conflict['type']} [{conflict.get('severity', 'unknown')}] : {conflict['meaning']}")
    return "\n".join(lines) + "\n"


def render_html(result: dict) -> str:
    resolution = result["resolution"]
    selected = resolution["selected"]
    candidates = "".join(
        f"<li><code>{html.escape(c['path'])}</code> — {html.escape(c['manager'])} (source: {html.escape(c['source'])}; evidence: {html.escape(c.get('evidence', 'UNKNOWN'))})</li>"
        for c in resolution["candidates"]
    ) or "<li>No matching registration</li>"
    conflicts = "".join(
        f"<li>{html.escape(c['type'])}: {html.escape(c['meaning'])}</li>"
        for c in result.get("conflicts", [])
    ) or "<li>None detected</li>"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>QNX PathScope Report</title>
<style>body{{font-family:system-ui,max-width:900px;margin:2rem auto;padding:0 1rem}}code{{background:#eee;padding:.15rem .3rem}}section{{border:1px solid #ddd;border-radius:.5rem;padding:1rem;margin:1rem 0}}</style>
</head><body><h1>QNX PathScope</h1>
<section><h2>Requested path</h2><code>{html.escape(resolution['requested_path'])}</code></section>
<section><h2>Candidate registrations</h2><ul>{candidates}</ul></section>
<section><h2>Resolution</h2><p>Status: {html.escape(resolution['status'])}</p><p>{html.escape(resolution['reason'])}</p><p>Likely candidate: {html.escape(selected['manager'] if selected else 'unknown')} (no routing guarantee)</p><p>Evidence: {html.escape(selected.get('evidence', 'UNKNOWN') if selected else 'UNKNOWN')}</p><p>Normalization: {html.escape(resolution.get('normalization', 'unchanged'))}</p></section>
<section><h2>Unknown information</h2><ul>{''.join(f'<li>{html.escape(v)}</li>' for v in resolution['unknowns'])}</ul></section>
<section><h2>Conflicts</h2><ul>{conflicts}</ul></section></body></html>"""


def write_report(result: dict, output: str, format: str) -> None:
    path = Path(output)
    path.parent.mkdir(parents=True, exist_ok=True)
    if format == "json":
        content = to_json(result)
    elif format == "html":
        content = render_html(result)
    else:
        content = render_terminal(result)
    path.write_text(content, encoding="utf-8")
