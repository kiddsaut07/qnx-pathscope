import json
from dataclasses import replace
from pathlib import Path

from .models import (
    EVIDENCE_CORRELATED,
    EVIDENCE_OBSERVED,
    EVIDENCE_UNKNOWN,
    MountEntry,
    Registration,
)


def _validate_snapshot_path(path_value: object, context: str) -> str:
    if not isinstance(path_value, str) or not path_value:
        raise ValueError(f"{context}: 'path' must be a non-empty string")
    if "\x00" in path_value:
        raise ValueError(f"{context}: 'path' contains a NUL byte")
    if not path_value.startswith("/"):
        raise ValueError(f"{context}: observed path must be absolute: {path_value}")
    if "//" in path_value:
        raise ValueError(f"{context}: observed path contains double slashes: {path_value}")
    if path_value != "/" and path_value.endswith("/"):
        raise ValueError(f"{context}: observed path contains a trailing slash: {path_value}")
    return path_value


def parse_mount_entries(snapshot: dict) -> list[MountEntry]:
    entries = []
    mount_items = snapshot.get("mount_entries")
    if not isinstance(mount_items, list):
        raise ValueError("Snapshot 'mount_entries' must be a JSON list")

    for index, item in enumerate(mount_items):
        context = f"Mount entry #{index + 1}"
        evidence = EVIDENCE_OBSERVED
        if isinstance(item, str):
            path_value = item
            raw = item
            pid = None
            manager = None
        elif isinstance(item, dict):
            unknown_keys = set(item) - {"path", "pid", "manager", "raw", "evidence"}
            if unknown_keys:
                raise ValueError(f"{context}: unknown field(s): {', '.join(sorted(unknown_keys))}")
            if "path" not in item:
                raise ValueError(f"{context}: missing required field 'path'")
            path_value = item["path"]
            raw = item.get("raw", "")
            manager = item.get("manager")

            pid = item.get("pid")
            if pid is not None:
                if isinstance(pid, bool) or not isinstance(pid, int) or pid < 1:
                    raise ValueError(f"{context}: 'pid' must be a positive integer or null")

            evidence = item.get("evidence", EVIDENCE_OBSERVED)
            if evidence not in {EVIDENCE_OBSERVED, EVIDENCE_CORRELATED, EVIDENCE_UNKNOWN}:
                raise ValueError(f"{context}: unsupported mount evidence '{evidence}'")
        else:
            raise ValueError(f"{context}: must be a string or JSON object")

        path_value = _validate_snapshot_path(path_value, context)
        if not isinstance(raw, str):
            raise ValueError(f"{context}: 'raw' must be a string")
        if manager is not None and (not isinstance(manager, str) or not manager.strip()):
            raise ValueError(f"{context}: 'manager' must be a non-empty string or null")

        entries.append(MountEntry(
            path=path_value,
            pid=pid,
            manager=manager.strip() if isinstance(manager, str) else None,
            raw=raw,
            evidence=evidence,
        ))
    return entries


def correlate(snapshot_path: str, registrations: list[Registration]) -> tuple[list[MountEntry], list[Registration]]:
    input_path = Path(snapshot_path)
    try:
        raw = input_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise ValueError(f"Snapshot file does not exist: {snapshot_path}") from exc
    except PermissionError as exc:
        raise ValueError(f"Snapshot file cannot be read: {snapshot_path}") from exc
    except UnicodeDecodeError as exc:
        raise ValueError(f"Snapshot file is not valid UTF-8: {snapshot_path}") from exc

    try:
        document = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Invalid JSON snapshot in {snapshot_path} at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc

    if not isinstance(document, dict):
        raise ValueError("Snapshot document must be a JSON object")

    unknown_document_keys = set(document) - {
        "schema", "captured_at", "host", "collection", "mount_entries", "pidin", "processes", "fixture_type"
    }
    if unknown_document_keys:
        raise ValueError(
            f"Snapshot document has unknown top-level field(s): {', '.join(sorted(unknown_document_keys))}"
        )

    schema = document.get("schema")
    if schema is not None and schema != "qnx-pathscope/snapshot-v1":
        raise ValueError(f"Unsupported snapshot schema: {schema}")

    captured_at = document.get("captured_at")
    if captured_at is not None and not isinstance(captured_at, str):
        raise ValueError("Snapshot 'captured_at' must be a string or null")

    host = document.get("host")
    if host is not None:
        if not isinstance(host, dict):
            raise ValueError("Snapshot 'host' must be a JSON object or null")
        unknown_host_keys = set(host) - {"uname"}
        if unknown_host_keys:
            raise ValueError(
                f"Snapshot host has unknown field(s): {', '.join(sorted(unknown_host_keys))}"
            )

    collection = document.get("collection")
    if collection is not None:
        if not isinstance(collection, dict):
            raise ValueError("Snapshot 'collection' must be a JSON object or null")
        unknown_collection_keys = set(collection) - {
            "mount_status", "pidin_status", "uname_status", "time_status", "errors"
        }
        if unknown_collection_keys:
            raise ValueError(
                f"Snapshot collection has unknown field(s): {', '.join(sorted(unknown_collection_keys))}"
            )
        statuses = {
            name: collection.get(name)
            for name in ("mount_status", "pidin_status", "uname_status", "time_status")
        }
        for name, status in statuses.items():
            if status is not None and status not in {"ok", "failed", "partial", "unknown"}:
                raise ValueError(f"Snapshot '{name}' has unsupported value '{status}'")
        if collection.get("mount_status") not in (None, "ok"):
            raise ValueError("Snapshot is incomplete: mount collection did not complete successfully")
        if collection.get("pidin_status") not in (None, "ok"):
            pidin_status_note = "pidin unavailable; process names and correlations are UNKNOWN"

    fixture_type = document.get("fixture_type")
    if fixture_type is not None and fixture_type not in {"simulated", "real-qnx-target"}:
        raise ValueError(f"Unsupported snapshot fixture_type: {fixture_type}")

    mounts = parse_mount_entries(document)
    by_path = {reg.path: reg for reg in registrations}

    processes = document.get("processes", [])
    if not isinstance(processes, list):
        raise ValueError("Snapshot 'processes' must be a JSON list")

    pid_names: dict[int, str] = {}
    for index, process in enumerate(processes):
        context = f"Process #{index + 1}"
        if not isinstance(process, dict):
            raise ValueError(f"{context}: must be a JSON object")
        unknown_process_keys = set(process) - {"pid", "name", "raw", "evidence"}
        if unknown_process_keys:
            raise ValueError(f"{context}: unknown field(s): {', '.join(sorted(unknown_process_keys))}")
        pid = process.get("pid")
        if isinstance(pid, bool) or not isinstance(pid, int) or pid < 1:
            raise ValueError(f"{context}: 'pid' must be a positive integer")
        name = process.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"{context}: 'name' must be a non-empty string")
        evidence = process.get("evidence", EVIDENCE_OBSERVED)
        if evidence not in {EVIDENCE_OBSERVED, EVIDENCE_CORRELATED, EVIDENCE_UNKNOWN}:
            raise ValueError(f"{context}: unsupported evidence '{evidence}'")
        raw = process.get("raw", "")
        if not isinstance(raw, str):
            raise ValueError(f"{context}: 'raw' must be a string")
        pid_names[pid] = name.strip()

    combined: list[Registration] = []
    mount_by_path = {mount.path: mount for mount in mounts}

    for registration in registrations:
        mount = mount_by_path.get(registration.path)
        if mount:
            manager = mount.manager
            if manager is None and mount.pid is not None:
                manager = pid_names.get(mount.pid)
            combined.append(replace(
                registration,
                manager=(registration.manager if registration.manager != "unknown" else manager or "unknown"),
                pid=mount.pid if mount.pid is not None else registration.pid,
                evidence=EVIDENCE_CORRELATED,
                raw=(mount.raw if mount.raw else registration.raw),
            ))
        else:
            combined.append(registration)

    declared_paths = {registration.path for registration in registrations}
    for mount in mounts:
        if mount.path in declared_paths:
            continue
        manager = mount.manager or (pid_names.get(mount.pid) if mount.pid is not None else None)
        combined.append(Registration(
            path=mount.path,
            manager=manager or "unknown",
            pid=mount.pid,
            source="observed",
            evidence=EVIDENCE_OBSERVED,
            order=len(combined),
            raw=mount.raw,
        ))

    return mounts, combined
