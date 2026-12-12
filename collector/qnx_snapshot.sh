#!/bin/sh
# Read-only snapshot collector for QNX 8.0 targets.
set -u

out=${1:-qnx_pathscope_snapshot.json}
tmp=${out}.tmp.$$
errors=""
mount_status="ok"
pidin_status="ok"
uname_status="ok"
time_status="ok"

json_escape() {
    sed 's/\\/\\\\/g; s/"/\\"/g' 2>/dev/null
}

if [ -d /proc/mount ] && command -v find >/dev/null 2>&1; then
    mount_output=$(find /proc/mount -print 2>/dev/null) || mount_status="failed"
else
    mount_status="failed"
    errors="/proc/mount is absent or find is unavailable"
fi

if command -v pidin >/dev/null 2>&1; then
    pidin_output=$(pidin -F "%a %n" 2>/dev/null) || pidin_status="failed"
else
    pidin_status="failed"
    pidin_output=""
fi
if command -v uname >/dev/null 2>&1; then
    uname_output=$(uname -a 2>/dev/null) || uname_status="failed"
else
    uname_status="failed"
    uname_output=""
fi
if command -v date >/dev/null 2>&1; then
    captured_at=$(date '+%Y-%m-%dT%H:%M:%S%z' 2>/dev/null) || time_status="failed"
else
    time_status="failed"
    captured_at="unknown"
fi

if [ "$mount_status" = "failed" ]; then
    mount_output=""
fi
if [ "$pidin_status" = "failed" ]; then
    pidin_output=""
    errors="$errors pidin unavailable"
fi
if [ "$uname_status" = "failed" ]; then
    uname_output=""
    errors="$errors uname unavailable"
fi
if [ "$time_status" = "failed" ]; then
    captured_at="unknown"
    errors="$errors date unavailable"
fi

{
    printf '{\n'
    printf '  "schema": "qnx-pathscope/snapshot-v1",\n'
    printf '  "captured_at": "'
    printf '%s' "$captured_at" | json_escape
    printf '",\n'
    printf '  "host": {"uname": "'
    printf '%s' "$uname_output" | json_escape
    printf '"},\n'
    printf '  "collection": {"mount_status": "%s", "pidin_status": "%s", "uname_status": "%s", "time_status": "%s", "errors": "' "$mount_status" "$pidin_status" "$uname_status" "$time_status"
    printf '%s' "$errors" | json_escape
    printf '"},\n'
    printf '  "mount_entries": [\n'

    first=1
    printf '%s\n' "$mount_output" | sed '\|^/proc/mount/*$|d' | while IFS= read -r entry; do
        [ -n "$entry" ] || continue
        case "$entry" in
            /proc/mount/*) path=${entry#/proc/mount} ;;
            *) path=$entry ;;
        esac
        [ -n "$path" ] || continue
        [ "$first" -eq 1 ] || printf ',\n'
        first=0
        printf '    {"path": "'
        printf '%s' "$path" | json_escape
        printf '", "pid": null, "manager": null, "raw": "'
        printf '%s' "$entry" | json_escape
        printf '"}'
    done

    printf '\n  ],\n'
    printf '  "processes": [\n'

    first_process=1
    printf '%s\n' "$pidin_output" | while IFS= read -r process_line; do
        [ -n "$process_line" ] || continue
        pid=${process_line%% *}
        name=${process_line#* }
        case "$pid" in
            ''|*[!0-9]*) continue ;;
        esac
        [ "$pid" -gt 0 ] 2>/dev/null || continue
        [ "$first_process" -eq 1 ] || printf ',\n'
        first_process=0
        printf '    {"pid": %s, "name": "' "$pid"
        printf '%s' "$name" | json_escape
        printf '", "raw": "'
        printf '%s' "$process_line" | json_escape
        printf '", "evidence": "OBSERVED"}'
    done

    printf '\n  ],\n'
    printf '  "pidin": "'
    printf '%s' "$pidin_output" | json_escape
    printf '"\n'
    printf '}\n'
} > "$tmp" || {
    rm -f "$tmp"
    printf 'pathscope: snapshot write failed: %s\n' "$out" >&2
    exit 1
}

if [ "$mount_status" != "ok" ]; then
    rm -f "$tmp"
    printf 'pathscope: snapshot not written (mount_status=%s)\n' "$mount_status" >&2
    exit 1
fi

mv "$tmp" "$out" || {
    rm -f "$tmp"
    printf 'pathscope: cannot replace snapshot file: %s\n' "$out" >&2
    exit 1
}

printf 'Snapshot written to %s\n' "$out"
