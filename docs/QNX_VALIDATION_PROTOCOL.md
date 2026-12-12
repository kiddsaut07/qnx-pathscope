# QNX 8.0 validation protocol

This document describes the work needed for a real validation. It does not claim that validation has occurred.

## Preconditions

- QNX SDP 8.0 and a supported target or QEMU image are available.
- The collector runs with the permissions required to read `/proc/mount` and `pidin`.
- The target clock and available utilities are recorded.

## Collection

1. Copy `collector/qnx_snapshot.sh` to the target.
2. Run `./qnx_snapshot.sh qnx_pathscope_snapshot.json`.
3. Transfer the JSON file to the Linux host.
4. Run `pathscope validate` only for registration manifests.
5. Run `pathscope trace <path> --snapshot <file> --format json`.

A mount collection failure must produce no snapshot file. A pidin failure may produce a mount-only snapshot with explicit `pidin_status: failed`.

## Reproducible comparison

For one controlled Resource Manager:

1. Record the attached path and declared flags.
2. Record `/proc/mount` entries and raw output.
3. Record `pidin -F "%a %n"` output.
4. Perform a read-only `stat` or `open` probe on a separate test path.
5. Compare the observed result with the inferred candidate list.
6. Mark live server routing, flag behavior, or file-type behavior UNKNOWN until a reproducible target test establishes it.

Do not use write operations or delete/create test files on the target. No probe is automatically launched by snapshot analysis.
