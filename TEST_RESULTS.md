# Pre-release test result — 2026-12-25

- 17 automated unit/integration-simulation tests: all passed.
- Python compilation, CLI help and dry-run: passed.
- Verified official Hugging Face metadata includes the Phi-4 Mini Q4_K_M pinned revision, filename, byte size and SHA-256 expected by the downloader.
- No real model weights were downloaded as part of these tests.

Tested: install and plist generation, model menu/download, checksum failure/success, preserving a busy service, model switch, rollback after failed model loading or generation, stopped-state preservation, validated parameter changes, idle flag capability checks, benchmark history and matched comparisons, export/import, update failure recovery, diagnostics, migration, uninstall confirmation and protecting unmanaged files.

Not yet tested: actual M1 Metal acceleration, Homebrew package behavior, actual launchd lifecycle, complete real model file download, real inference or idle memory unloading. See TESTING.md for the hardware acceptance checklist. The public v0.1.0 pre-release is available. [GitHub Actions run #1](https://github.com/uzmcoco-git/llama-cpp-macos-manager/actions/runs/51824829566) passed on Ubuntu and macOS. These were simulated tests, not a real Metal inference benchmark.

`--self-update` is intentionally inactive pending a trusted self-update integrity mechanism.
