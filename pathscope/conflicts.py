from collections import defaultdict

from .models import Registration


def find_conflicts(registrations: list[Registration]) -> list[dict]:
    findings = []
    by_path = defaultdict(list)

    for reg in registrations:
        by_path[reg.path].append(reg)

    for path, regs in by_path.items():
        if len(regs) > 1:
            priority_flags = {
                flag
                for reg in regs
                for flag in reg.flags
                if flag in {"BEFORE", "AFTER"}
            }
            findings.append({
                "type": "duplicate_registration",
                "paths": [path],
                "path": path,
                "managers": [reg.manager for reg in regs],
                "evidence": sorted({reg.evidence for reg in regs}),
                "severity": "medium" if priority_flags else "low",
                "reason": "Multiple registrations use the same mountpoint.",
                "meaning": (
                    "This is an ambiguous exact mountpoint when no priority declaration is known."
                    if not priority_flags
                    else "Declared BEFORE/AFTER ordering may affect resolution; live server responses remain relevant."
                ),
                "limitations": ["Same-path registration order must be confirmed on the target"],
            })

    ordered = sorted(registrations, key=lambda reg: reg.path)
    seen_nested = set()
    for child in ordered:
        for parent in ordered:
            if parent.path == "/" or child.path == parent.path:
                continue
            if child.path.startswith(parent.path + "/"):
                key = (parent.path, child.path)
                if key in seen_nested:
                    continue
                seen_nested.add(key)
                findings.append({
                    "type": "nested_registration",
                    "paths": [parent.path, child.path],
                    "parent": parent.path,
                    "child": child.path,
                    "managers": [parent.manager, child.manager],
                    "evidence": sorted({parent.evidence, child.evidence}),
                    "severity": "low",
                    "reason": "A parent prefix and a child prefix overlap.",
                    "meaning": "This overlap is potentially valid; the child may be more specific for matching descendants.",
                    "limitations": ["DIR, OPAQUE, union, and server acceptance behavior may change the result"],
                })

    return sorted(findings, key=lambda finding: (finding["severity"] == "low", finding["type"], finding["paths"]))
