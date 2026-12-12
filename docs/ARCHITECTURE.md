# Architecture

```text
QNX 8.0 target
  /proc/mount
  pidin
  optional path probes
        |
        v
qnx_snapshot.sh
        |
        v
snapshot JSON
        |
        v
Linux host
  parser
  registration model
  snapshot correlation
  prefix resolver
  conflict detector
  explanation/report engine
        |
        v
terminal / JSON / HTML
```

## Evidence model

- `OBSERVED`: value present in a target snapshot.
- `CORRELATED`: snapshot value associated with a manifest entry or PID information.
- `DECLARED`: value supplied in a registrations manifest.
- `INFERRED`: result calculated from declarations and documented rules.
- `UNKNOWN`: no sufficient evidence was available.

No category is promoted to an exact routing guarantee. The resolver marks results as inferred candidates.
