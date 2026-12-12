import argparse
import sys

from .conflicts import find_conflicts
from .correlation import correlate
from .parser import parse_registrations
from .report import render_terminal, render_html, to_json, write_report
from .resolver import resolve_path


def registration_dict(reg):
    return {
        "path": reg.path,
        "manager": reg.manager,
        "flags": sorted(reg.flags),
        "pid": reg.pid,
        "source": reg.source,
        "evidence": reg.evidence,
        "raw": reg.raw,
    }


def build_result(path: str, registrations: list, snapshot: str | None = None):
    source_registrations = registrations
    mounts = None
    if snapshot:
        mounts, source_registrations = correlate(snapshot, registrations)

    resolution = resolve_path(path, source_registrations)
    result = {
        "requested_path": path,
        "resolution": {
            "requested_path": resolution.requested_path,
            "normalization": resolution.normalization,
            "candidates": [registration_dict(reg) for reg in resolution.candidates],
            "selected": registration_dict(resolution.selected) if resolution.selected else None,
            "status": resolution.status,
            "reason": resolution.reason,
            "confidence": "INFERRED",
            "guarantee": False,
            "unknowns": list(resolution.unknowns),
        },
        "conflicts": find_conflicts(source_registrations),
        "snapshot": snapshot,
        "mount_entries": [
            {
                "path": mount.path,
                "pid": mount.pid,
                "manager": mount.manager,
                "raw": mount.raw,
                "evidence": mount.evidence,
            }
            for mount in mounts
        ] if mounts else [],
        "evidence_levels": {
            "OBSERVED": "present in runtime snapshot",
            "CORRELATED": "associated across snapshot data",
            "DECLARED": "provided by manifest",
            "INFERRED": "calculated by PathScope",
            "UNKNOWN": "not available",
        },
    }
    return result


def build_parser():
    parser = argparse.ArgumentParser(prog="pathscope", description="Analyze QNX pathname-space registrations")
    sub = parser.add_subparsers(dest="command", required=True)

    trace = sub.add_parser("trace", help="Trace one absolute path")
    trace.add_argument("path", help="Absolute QNX path, for example /dev/diag/log")
    trace.add_argument("-r", "--registrations", default="examples/registrations.json")
    trace.add_argument("-s", "--snapshot")
    trace.add_argument("-f", "--format", choices=("terminal", "json", "html"), default="terminal")
    trace.add_argument("-o", "--output")

    validate = sub.add_parser("validate", help="Validate a registrations file")
    validate.add_argument("registrations")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        if args.command == "validate":
            registrations = parse_registrations(args.registrations)
            print(f"Validated {len(registrations)} registrations in {args.registrations}")
            return 0

        registrations = parse_registrations(args.registrations)
        result = build_result(args.path, registrations, args.snapshot)

        if args.format == "terminal":
            content = render_terminal(result)
        elif args.format == "json":
            content = to_json(result)
        else:
            content = render_html(result)

        if args.output:
            write_report(result, args.output, args.format)
            print(f"Report written to {args.output}")
        else:
            print(content, end="")
        return 0
    except (ValueError, OSError) as exc:
        print(f"pathscope: error: {exc}", file=sys.stderr)
        return 2
