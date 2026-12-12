from dataclasses import dataclass

from .models import Registration


@dataclass(frozen=True)
class Resolution:
    requested_path: str
    candidates: tuple[Registration, ...]
    selected: Registration | None
    status: str
    reason: str
    unknowns: tuple[str, ...]
    normalization: str = ""


def normalize_path(path: str) -> str:
    if not isinstance(path, str):
        raise ValueError("Requested path must be a string")
    if not path:
        raise ValueError("Requested path must not be empty")
    if "\x00" in path:
        raise ValueError("Requested path contains a NUL byte")
    if not path.startswith("/"):
        raise ValueError("Requested path must be absolute")

    parts: list[str] = []
    for part in path.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if parts:
                parts.pop()
            continue
        parts.append(part)
    return "/" + "/".join(parts)


def _path_matches(requested: str, registration_path: str) -> bool:
    return requested == registration_path or (
        registration_path == "/" and requested.startswith("/")
    ) or requested.startswith(registration_path + "/")


def resolve_path(path: str, registrations: list[Registration]) -> Resolution:
    requested = normalize_path(path)
    normalization = "unchanged" if requested == path else f"normalized from '{path}' to '{requested}'"
    candidates: list[Registration] = []

    for reg in registrations:
        if requested == reg.path:
            candidates.append(reg)
        elif _path_matches(requested, reg.path) and "DIR" in reg.flags:
            candidates.append(reg)

    if not candidates:
        unknowns = (
            "runtime server response",
            "file type",
            "mount pass-through behavior",
            "process activity after collection",
        )
        return Resolution(
            requested,
            (),
            None,
            "not_resolved",
            "No matching exact or documented directory-prefix registration is known",
            unknowns,
            normalization,
        )

    longest = max(len(reg.path) for reg in candidates)
    longest_candidates = [reg for reg in candidates if len(reg.path) == longest]

    def rank(reg: Registration):
        if "BEFORE" in reg.flags:
            return (0, reg.order)
        if "AFTER" in reg.flags:
            return (2, -reg.order)
        return (1, -reg.order)

    selected = min(longest_candidates, key=rank)
    exact = selected.path == requested
    desc = "exact match" if exact else "directory-prefix match"

    unknowns = [
        "runtime server response",
        "file type",
        "OPAQUE, SELF, union, and mount pass-through interactions",
        "process state may have changed after collection",
    ]
    if any("OPAQUE" in reg.flags for reg in longest_candidates):
        unknowns.append("OPAQUE: shorter-prefix fallback is not fully modeled")
    if any("SELF" in reg.flags for reg in longest_candidates):
        unknowns.append("SELF: deadlock and re-entry behavior are not modeled")

    reason = (
        f"Longest matching documented prefix: {desc} at {selected.path}; "
        "this is a candidate only, not a guaranteed handler"
    )

    return Resolution(
        requested,
        tuple(sorted(candidates, key=lambda r: (len(r.path), r.order), reverse=True)),
        selected,
        "candidate_inferred",
        reason,
        tuple(unknowns),
        normalization,
    )
