# QNX rules modeled by the MVP

Official references:

- [Pathname management](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/proc_PATHMAN.html)
- [Resolving pathnames](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.sys_arch/topic/proc_Resolving_pathnames.html)
- [`resmgr_attach()`](https://www.qnx.com/developers/docs/8.0/com.qnx.doc.neutrino.lib_ref/topic/r/resmgr_attach.html)

The implemented model is deliberately conservative:

- Exact path registrations match exactly.
- `_RESMGR_FLAG_DIR` is required for a directory prefix to match descendants.
- The longest matching prefix is listed as the primary candidate.
- `_RESMGR_FLAG_BEFORE` is ranked before ordinary and `_AFTER` candidates.
- Ordinary registrations are ranked before `_AFTER` candidates.
- `_RESMGR_FLAG_OPAQUE` and `_RESMGR_FLAG_SELF` are reported as unknown or risky interactions, not fully simulated.
- Component boundaries are respected; `/dev` does not match `/device` or `/dev-other`.

The result is an **inferred candidate analysis**. It does not guarantee which Resource Manager will accept a real open request. Live server responses, file types, union directories, permissions, pass-through mounts, and process changes remain outside or incomplete in the MVP.
