# Snapshot schema

Schema identifier: `qnx-pathscope/snapshot-v1`

A snapshot is a JSON object. `fixture_type` must be `simulated` or `real-qnx-target`.

```json
{
  "schema": "qnx-pathscope/snapshot-v1",
  "fixture_type": "simulated",
  "captured_at": "2026-12-12T20:00:00+0100",
  "host": {"uname": "..."},
  "collection": {
    "mount_status": "ok",
    "pidin_status": "ok",
    "uname_status": "ok",
    "time_status": "ok",
    "errors": ""
  },
  "mount_entries": [
    {"path": "/dev", "pid": 42, "manager": null, "raw": "raw mount evidence", "evidence": "OBSERVED"}
  ],
  "processes": [
    {"pid": 42, "name": "devc-example", "raw": "42 devc-example", "evidence": "OBSERVED"}
  ],
  "pidin": "raw optional pidin output"
}
```

## Provenance rules

- `mount_entries` come only from `/proc/mount` or an explicitly labeled fixture.
- `processes` comes only from structured `pidin` output.
- Free-text `pidin` is retained as raw evidence only; it must not create PIDs.
- A missing PID, process, or `pidin_status: failed` means UNKNOWN, not a failed correlation.
- `fixture_type: real-qnx-target` may be used only after an actual QNX 8.0 collection.
