# Pre-release candidate test results — v0.2.0

## Software checks (2026-12-25)

- 33 isolated unit/CLI integration-simulation tests passed (Linux cloud host; external commands, launchd and model API mocked).
- Python syntax, actual CLI `--help` and install/self-update/reset-params JSON dry runs passed.
- Current official GitHub source was independently fetched using the new pinned-commit API path: commit `155be13625912a24fc4faebc087cb1d3721155d8`, 39,545 bytes, Git blob SHA/size and Python syntax matched; the official public source at test time was v0.1.0. No actual installed command was replaced during this network read.
- Runtime/login independence tested in all four mocked states, including a legacy disabled override, model/config rollback preserving startup, and guarded external login registration and symlinked LaunchAgents directory; failed legacy migration restores the original disabled override and runtime. No actual launchd service was loaded.
- Verified model identity rehash, API alias, reported model path, active configuration/weight-file identity and configured backend validation before/after measurement, automatic matching benchmark comparison, rejection of corrupt and legacy baselines and oversized history, and no invented reference performance.
- Source update tests verified pinned commit lookup, checksum/size and syntax rejection, downgrade protection, cancellation, symbolic link and foreign destination refusal, atomic replacement and no execution of downloaded source or service mutation. The installed candidate update path itself has not been exercised against a newly published v0.2.0 commit.

## Historical v0.1.0 validation

The 17 original isolated automated tests passed. [GitHub Actions run #1](https://github.com/uzmcoco-git/llama-cpp-macos-manager/actions/runs/51824829566) passed on Ubuntu and macOS; tests simulated Homebrew and launchd. Official Hugging Face metadata was verified for the default Phi-4 Mini Q4_K_M file. No real model weights or GPU inference were exercised.

## Still pending

Actual M1/Metal inference, real Homebrew upgrade and rollback, launchd boot/login/logout lifecycle and service behavior, full real model download, real benchmark and idle memory freeing. See [TESTING.md](TESTING.md). This candidate has not been publicly released or run through GitHub CI. Simulated results are not physical Mac performance results.
