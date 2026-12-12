import json
from pathlib import Path

from .models import EVIDENCE_DECLARED, Registration


SUPPORTED_FLAGS = frozenset({
    "DIR",
    "BEFORE",
    "AFTER",
    "OPAQUE",
    "SELF",
    "FTYPEALL",
    "FTYPEONLY",
    "DETACH_CTP",
})
SUPPORTED_REGISTRATION_KEYS = frozenset({
    "path", "manager", "flags", "pid", "source", "evidence", "raw"
})


def _validate_path(path_value: object, context: str) -> str:
    if not isinstance(path_value, str):
        raise ValueError(f"{context}: 'path' must be a string")
    if not path_value:
        raise ValueError(f"{context}: 'path' must not be empty")
    if "\x00" in path_value:
        raise ValueError(f"{context}: 'path' contains a NUL byte")
    if not path_value.startswith("/"):
        raise ValueError(f"{context}: registration path must be absolute: {path_value}")

    # Reject malformed POSIX-style components rather than silently changing
    # the identity of a registration.
    if "//" in path_value:
        raise ValueError(f"{context}: double slashes are not accepted: {path_value}")
    if any(part == ".." for part in path_value.split("/")):
        raise ValueError(f"{context}: '..' path components are not accepted: {path_value}")
    if any(part == "." for part in path_value.split("/")):
        raise ValueError(f"{context}: '.' path components are not accepted: {path_value}")
    if path_value != "/" and path_value.endswith("/"):
        raise ValueError(f"{context}: trailing slash is not accepted: {path_value}")
    return path_value


def parse_registrations(path: str) -> list[Registration]:
    input_path = Path(path)
    if input_path.suffix.lower() != ".json":
        raise ValueError("Unsupported registrations format: only JSON (.json) is supported")

    try:
        raw = input_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise ValueError(f"Registrations file does not exist: {path}") from exc
    except PermissionError as exc:
        raise ValueError(f"Registrations file cannot be read: {path}") from exc
    except UnicodeDecodeError as exc:
        raise ValueError(f"Registrations file is not valid UTF-8: {path}") from exc

    try:
        document = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Invalid JSON in {path} at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc

    if not isinstance(document, dict):
        raise ValueError("Registrations document must be a JSON object")

    unknown_document_keys = set(document) - {"schema", "fixture_type", "registrations"}
    if unknown_document_keys:
        raise ValueError(
            f"Registrations document has unknown top-level field(s): {', '.join(sorted(unknown_document_keys))}"
        )

    schema = document.get("schema")
    if schema is not None and schema != "qnx-pathscope/registrations-v1":
        raise ValueError(f"Unsupported registrations schema: {schema}")

    fixture_type = document.get("fixture_type")
    if fixture_type is not None and fixture_type not in {"simulated", "real-qnx-target"}:
        raise ValueError(f"Unsupported registration fixture_type: {fixture_type}")

    registrations = document.get("registrations")
    if not isinstance(registrations, list):
        raise ValueError("Registrations document must contain a 'registrations' list")

    result = []
    for order, item in enumerate(registrations):
        context = f"Registration #{order + 1}"
        if not isinstance(item, dict):
            raise ValueError(f"{context}: must be a JSON object")

        unknown_keys = set(item) - SUPPORTED_REGISTRATION_KEYS
        if unknown_keys:
            raise ValueError(
                f"{context}: unknown field(s): {', '.join(sorted(unknown_keys))}"
            )

        if "path" not in item:
            raise ValueError(f"{context}: missing required field 'path'")
        path_value = _validate_path(item["path"], context)

        manager = item.get("manager", "unknown")
        if not isinstance(manager, str) or not manager.strip():
            raise ValueError(f"{context}: 'manager' must be a non-empty string")

        flags = item.get("flags", [])
        if isinstance(flags, str):
            raise ValueError(f"{context}: 'flags' must be a JSON list of strings")
        if not isinstance(flags, list) or not all(isinstance(flag, str) for flag in flags):
            raise ValueError(f"{context}: 'flags' must be a JSON list of strings")

        normalized_flags = set()
        for flag in flags:
            normalized_flag = flag.upper()
            if normalized_flag not in SUPPORTED_FLAGS:
                raise ValueError(
                    f"{context}: unsupported resmgr flag '{flag}'"
                )
            normalized_flags.add(normalized_flag)

        pid = item.get("pid")
        if pid is not None:
            if isinstance(pid, bool) or not isinstance(pid, int) or pid < 1:
                raise ValueError(f"{context}: 'pid' must be a positive integer or null")

        source = item.get("source", "declared")
        if not isinstance(source, str):
            raise ValueError(f"{context}: 'source' must be a string")

        evidence = item.get("evidence", EVIDENCE_DECLARED)
        if not isinstance(evidence, str):
            raise ValueError(f"{context}: 'evidence' must be a string")
        evidence = evidence.upper()
        if evidence not in {"DECLARED", "OBSERVED", "CORRELATED", "INFERRED", "UNKNOWN"}:
            raise ValueError(f"{context}: unsupported evidence category '{evidence}'")

        raw = item.get("raw", "")
        if not isinstance(raw, str):
            raise ValueError(f"{context}: 'raw' must be a string")

        result.append(Registration(
            path=path_value,
            manager=manager.strip(),
            flags=frozenset(normalized_flags),
            pid=pid,
            source=source,
            evidence=evidence,
            order=order,
            raw=raw,
        ))
    return result
