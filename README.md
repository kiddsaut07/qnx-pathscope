<div align="center">

# QNX PathScope

**Analyse locale de l'espace de noms des chemins QNX Neutrino**

[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Runtime dependencies](https://img.shields.io/badge/runtime%20dependencies-none-brightgreen)](#requirements)
[![Evidence model](https://img.shields.io/badge/evidence-observed%20%7C%20correlated%20%7C%20declared%20%7C%20inferred%20%7C%20unknown-7B61FF)](#evidence-model)

*A lightweight Linux host CLI for parsing registrations, correlating QNX runtime snapshots, detecting conflicts, and producing transparent candidate analyses — without pretending that unresolved runtime behavior is known.*

[Quick start](#quick-start) · [How it works](#how-it-works) · [Reports](#reports) · [Evidence model](#evidence-model) · [Validation](#validation-status) · [Documentation](#documentation)

</div>

---

<p align="center">
  <img src="docs/assets/qnx-pathscope-flow.svg" alt="Animated QNX PathScope data pipeline" width="100%">
</p>

<details open>
<summary><strong>Terminal preview</strong></summary>

```text
$ python3 -m pathscope trace /dev/diag/log --format terminal

QNX PATHSPACE ANALYSIS

Requested path:
  /dev/diag/log

Candidate registrations:
  /dev/diag/log
  Manager: log-manager
  Evidence: DECLARED

Resolution:
  Status: candidate_inferred
  Likely candidate: log-manager
  Guarantee: none
  Reason: exact or longest-prefix candidate; live validation required

Conflicts:
  nested_registration — /dev/diag/log overlaps /dev/diag

Unknown:
  runtime server response · file type · mount pass-through behavior
```

</details>

<table>
<tr>
<td align="center"><strong>Strict parsing</strong><br><sub>JSON only · malformed input rejected</sub></td>
<td align="center"><strong>Stdlib-only</strong><br><sub>no third-party runtime dependency</sub></td>
<td align="center"><strong>Transparent evidence</strong><br><sub>declared · observed · inferred · unknown</sub></td>
<td align="center"><strong>Three report formats</strong><br><sub>terminal · JSON · HTML</sub></td>
</tr>
</table>

## The problem

On QNX Neutrino, more than one registration can belong to the same pathname namespace. Prefixes, exact paths, priorities, mount information, process state, flags, and live server behavior can affect which Resource Manager is relevant.

**QNX PathScope does not claim to reproduce that routing algorithm exactly.**

It provides a reproducible, stdlib-only analysis layer that:

- separates declarations from runtime observations;
- correlates structured snapshot fields when the evidence supports it;
- identifies exact and directory-prefix candidates;
- reports duplicate and nested registrations;
- labels unknown or only partially modeled behavior explicitly.

> **The output is evidence for investigation, not a guaranteed routing decision.**

## Quick start

### Requirements

- Python 3.10 or newer
- Linux host environment
- No third-party runtime dependencies

### Install

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -e .
```

### Trace a path

```bash
python3 -m pathscope trace /dev/diag/log \
  --registrations examples/registrations.json
```

### Import a snapshot

```bash
python3 -m pathscope trace /dev/diag/log \
  --registrations examples/registrations.json \
  --snapshot examples/simulated_snapshot.json \
  --format json
```

### Validate a manifest

```bash
python3 -m pathscope validate examples/registrations.json
```

### Generate a report

```bash
python3 -m pathscope trace /dev/diag/log \
  --registrations examples/registrations.json \
  --snapshot examples/simulated_snapshot.json \
  --format html \
  --output report.html
```

## How it works

```mermaid
flowchart LR
    A[("QNX target")] --> B["/proc/mount\npidin"]
    B --> C["qnx_snapshot.sh"]
    D["Registrations manifest"] --> E["JSON parser"]
    C --> F["Snapshot JSON"]
    F --> G["Snapshot validator"]
    G --> H["Evidence correlator"]
    E --> H
    H --> I["Prefix resolver"]
    I --> J["Conflict detector"]
    J --> K["Report engine"]
    K --> L1["Terminal"]
    K --> L2["JSON"]
    K --> L3["HTML"]

    style A fill:#4a5568,stroke:#1a202c,color:#fff
    style C fill:#2563eb,stroke:#1d4ed8,color:#fff
    style H fill:#7c3aed,stroke:#5b21b6,color:#fff
    style K fill:#059669,stroke:#047857,color:#fff
```

### 1. Parse declarations

The registration manifest is strict JSON. It validates:

- absolute, normalized paths;
- supported resmgr flags;
- PID values, where supplied;
- evidence categories;
- unknown or malformed fields.

### 2. Correlate runtime evidence

A snapshot can associate mount entries with process/PID information. However, free-text `pidin` output is retained as raw evidence only; it is never converted into a PID by guessing.

### 3. Resolve candidates

The resolver considers exact matches and directory-prefix matches, then applies the modeled priority subset:

- `BEFORE` is modeled as highest priority;
- ordinary registrations precede `AFTER` in the modeled ranking;
- the longest documented prefix is preferred.

This is a **candidate analysis**, not a claim of guaranteed runtime selection.

### 4. Explain unknowns

Every result can carry unknown fields such as live server response, file type, process changes after collection, OPAQUE/SELF interactions, union directories, and mount pass-through behavior.

## Evidence model

| Level | Meaning | How it is used |
|---|---|---|
| `DECLARED` | Provided by the registrations manifest | Declaration of the registration data supplied by the user |
| `OBSERVED` | Present in a runtime snapshot or explicitly labeled fixture | Mount/process snapshot evidence |
| `CORRELATED` | Associated across snapshot data | The declared entry is linked to a matching observed mount/PID |
| `INFERRED` | Calculated by PathScope | Candidate ordering and match classification |
| `UNKNOWN` | Insufficient evidence | The result remains explicitly uncertain |

No evidence category is promoted to exact routing certainty.

```mermaid
stateDiagram-v2
    [*] --> DECLARED: manifest
    [*] --> OBSERVED: mount / process snapshot
    DECLARED --> CORRELATED: matching mount/PID evidence
    OBSERVED --> CORRELATED: matching declared path
    CORRELATED --> INFERRED: candidate analysis
    DECLARED --> INFERRED: longest-prefix analysis
    INFERRED --> UNKNOWN: runtime behavior unavailable
    UNKNOWN --> [*]
```

## Reports

### Terminal

Designed for direct inspection in a shell:

- requested path and normalization;
- candidate registrations;
- likely candidate, clearly labeled as inferred;
- conflicts and unknown information;
- guarantee status.

### JSON

Suitable for automation and reproducible investigation. The report includes:

- resolution status and reason;
- normalized path;
- candidates and selected candidate;
- evidence levels;
- mount entries;
- conflicts;
- unknown fields;
- confidence and guarantee metadata.

### HTML

Suitable for readable local reports. The HTML output contains escaped path, manager, evidence, resolution, unknown, and conflict values.

## Conflict detection

The conflict engine reports two well-bounded classes:

| Conflict | Meaning |
|---|---|
| `duplicate_registration` | Multiple registrations use the same mountpoint |
| `nested_registration` | A parent prefix and child prefix overlap |

Conflicts are structural findings. They do not assert which server is selected at runtime.

## Collect a target snapshot

Copy the read-oriented collector to a QNX target:

```sh
./qnx_snapshot.sh qnx_pathscope_snapshot.json
```

The collector attempts to collect:

- `/proc/mount` entries;
- `pidin -F "%a %n"` process lines;
- `uname -a`;
- a timestamp.

A mount collection failure causes the snapshot not to be written. A failed `pidin` collection can still produce a mount-only snapshot with `pidin_status: failed` and an explicit UNKNOWN note for process correlation.

> The collector has not been executed under QNX 8.0 in this repository's validation. It has only undergone static and shell-syntax checks.

## Manifest format

```json
{
  "schema": "qnx-pathscope/registrations-v1",
  "registrations": [
    {
      "path": "/dev",
      "manager": "dev-manager",
      "flags": ["DIR"],
      "source": "declared_example",
      "evidence": "DECLARED"
    }
  ]
}
```

Supported flags:

```text
DIR  BEFORE  AFTER  OPAQUE  SELF
FTYPEALL  FTYPEONLY  DETACH_CTP
```

YAML is intentionally unsupported by the MVP.

## Snapshot provenance

A snapshot is marked as real target evidence only with:

```json
"fixture_type": "real-qnx-target"
```

That label must correspond to a collection on an actual QNX 8.0 environment. The repository explicitly distinguishes this from fixtures:

- `examples/simulated_snapshot.json` is simulated evidence;
- `examples/sample_snapshot.json` is a sample fixture;
- no example is real-QNX evidence unless it was collected as documented.

See [Snapshot schema](docs/SNAPSHOT_SCHEMA.md) and the [validation protocol](docs/QNX_VALIDATION_PROTOCOL.md).

## Validation status

### Locally tested

- CLI success and error paths;
- strict JSON parsing;
- path normalization and component boundaries;
- exact and directory-prefix matching;
- priority and nested-prefix tests;
- duplicate and nested conflict detection;
- JSON and HTML report generation;
- snapshot schema and mount/PID correlation fixtures;
- 40 unit tests at the last repository validation run.

### Locally checked, not target-validated

- collector shell syntax;
- JSON snapshot shape;
- `pidin` text handling;
- report serialization.

### Not claimed

- execution of the collector under QNX 8.0;
- complete `/proc/mount` interpretation;
- complete `resmgr_attach()` flag semantics;
- live server routing;
- file-type or permission resolution;
- union-directory behavior;
- mount pass-through behavior;
- process-state behavior after collection.

## Project boundaries

| In scope | Outside or incomplete |
|---|---|
| Manifest parsing | Guaranteed runtime routing |
| Snapshot correlation | Complete resmgr flag semantics |
| Prefix matching | Live server response |
| Conflict detection | File-type or permission decisions |
| Evidence labeling | Links, security policy, dynamic attach/detach |
| Terminal / JSON / HTML reports | Automatic changes to a target |

The snapshot format may not expose every `resmgr_attach()` flag. Unknowns remain unknown instead of being fabricated.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Snapshot schema](docs/SNAPSHOT_SCHEMA.md)
- [QNX rules](docs/QNX_RULES.md)
- [Limitations](docs/LIMITATIONS.md)
- [QNX validation protocol](docs/QNX_VALIDATION_PROTOCOL.md)

## Tests

```bash
python3 -m unittest discover -s tests -v
```

The test suite uses fixtures and temporary directories only. It does not require root or a QNX target.

## License

MIT — see [LICENSE](LICENSE).

## Technical demonstration

<p align="center">
  <a href="docs/media/qnx-pathscope-demo.mp4">
    <img src="docs/assets/qnx-pathscope-flow.svg" alt="Watch the QNX PathScope technical simulation" width="100%">
  </a>
</p>

<p align="center">
  <a href="docs/media/qnx-pathscope-demo.mp4"><strong>▶ Watch the 1080p technical demonstration</strong></a>
  · <a href="docs/media/qnx-pathscope-demo.srt">English subtitles</a>
</p>

The demonstration is an **AI-generated reconstructed simulation**, not a recording of physical or virtual QNX hardware.
