# Pre-release candidate test results — v0.3.0

## Software checks (2026-12-25)

- 36 isolated automated tests passed (Linux cloud host; external commands, launchd and model API mocked).
- Real CLI entry point: concise six-section help; all removed redundant flags, old positional commands, abbreviated options, and multiple-command combinations rejected with exit 2.
- Verified merged model listing schema, recorded SHA-256/size, deduplicated stored weights, missing/invalid-file exclusion and no full-file hashing on listing; benchmark SHA-256 verification remains in place.
- Verified context and idle settings through `--set-params`, including disabled idle sleep and invalid-value rejection; automatic benchmark comparison retained.
- All prior manager regression tests remain, including independent login/runtime state, validated settings, source update verification, rollback and guarded migration. Existing service/config/model paths and schema are unchanged.
- Python compilation, CLI help and JSON dry runs passed. No real service was created, started, changed or removed.

## Historical v0.2.0 validation

33 isolated tests passed on the local test host and from a fresh public clone. [GitHub Actions run #7](https://github.com/uzmcoco-git/llama-cpp-macos-manager/actions/runs/51837491675) passed on Ubuntu and macOS for commit `99264eb2025ec0d49c0bc705c466bdc1cfbce5ec`. v0.2.0 was published as a pre-release. The tests used simulated launchd, Homebrew and server responses, not physical Mac inference.

## Historical v0.1.0 validation

The original 17 isolated tests passed. [GitHub Actions run #1](https://github.com/uzmcoco-git/llama-cpp-macos-manager/actions/runs/51824829566) passed on Ubuntu and macOS; tests simulated Homebrew and launchd. Official Hugging Face metadata was verified for the default Phi-4 Mini Q4_K_M file. No real model weights or GPU inference were exercised.

## Still pending

Actual M1/Metal inference, real Homebrew upgrade and rollback, launchd boot/login/logout lifecycle and service behavior, full real model download, real benchmark and idle memory freeing. See [TESTING.md](TESTING.md). v0.3.0 candidate has not been publicly released or run through GitHub CI. Simulated results are not physical Mac performance results.
