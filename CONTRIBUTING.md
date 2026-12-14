# Contributing device modules

Propose a module with a pull request against this repository. End users receive approved drivers in a subsequent Control-It app update; the app does not install a driver directly from this repository.

Include the supported models and firmware, public protocol documentation or permission to use it, setup instructions, and known limitations. Describe which checks are simulated and which were performed with physical hardware. Never include credentials, private packet captures or secrets.

Run `python3 scripts/validate.py .` and `python3 scripts/ci_check.py` locally. The latter checks metadata and JavaScript syntax, plus an OBS mock smoke test; it is not a substitute for protocol fixtures or hardware tests. Update the manifest hash for changed files. Tests run driver code in a separate process; only run untrusted submissions in an appropriately isolated environment.

Maintainers review the source, security-sensitive APIs, protocol behavior, test evidence, compatibility and documentation before merging. A merge alone does not install a driver. A maintainer selects a reviewed commit, verifies its provenance and copies approved files into the app repository for a normal app release. Configure branch protection and required reviews in GitHub; this file cannot enforce repository settings.
