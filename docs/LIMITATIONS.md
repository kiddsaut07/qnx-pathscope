# Limitations

- Registration manifests are JSON only; a `.yaml`/`.yml` file is rejected rather than partially parsed.
- `/proc/mount` may not expose all `resmgr_attach()` flags or exact mount ordering.
- `_RESMGR_FLAG_BEFORE`, `_AFTER`, `_OPAQUE`, `_DIR`, `_SELF`, file types, union directories, and pass-through behavior are only partially modeled.
- The resolver does not guarantee which server will accept a real request.
- Links, permissions, security policies, dynamic detach/attach, and process death after collection are outside the MVP.
- The collector has only been checked statically and by shell syntax validation; it has not been executed on QNX 8.0.
- Examples are synthetic and must not be presented as real QNX validation.
