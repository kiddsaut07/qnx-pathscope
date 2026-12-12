# QNX PathScope workspace instructions

- This is a Python 3.10+ CLI project with no third-party runtime dependencies.
- The core model must distinguish observed, declared, inferred, and unknown information.
- Do not claim exact runtime resolution rules beyond the documented subset.
- `/proc/mount` data is partial runtime evidence, never proof of all `resmgr_attach()` flags.
- Keep the host implementation lightweight and stdlib-only.
- Add or update tests when changing parser, resolver, or report behavior.
