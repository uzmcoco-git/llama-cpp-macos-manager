# Changelog

## 0.2.0 — pre-release candidate

- Shared command standard: `--get-params`, `--set-params`, `--reset-params` and independent login/runtime controls.
- **Behavior change:** start/stop now affect only the current server; enable/disable only future login startup. A canonical runtime plist stays outside LaunchAgents. Preserves v0.1.0 startup state during conversion.
- Automatic benchmark comparisons using a rehashed model, matching settings, configured backend/device availability, Mac model/memory and token counts. Older unverified baselines are retained but excluded.
- Opt-in manager self-update from a pinned official GitHub commit, verifying Git blob SHA/size and Python syntax without executing downloaded source.
- Preserves existing command name, settings schema, model cache, prior release and compatibility aliases.

## Previous unreleased documentation changes

- Project repository renamed to llama-cpp-macos-manager; the existing CLI and release tags remain compatible.

- Standardized bilingual documentation, contribution and security guidance.
- Recorded the initial CI result and clarified release status.
- Updated the CI checkout action and scoped permissions.

## [0.1.0](https://github.com/uzmcoco-git/llama-cpp-macos-manager/releases/tag/v0.1.0) — 2026-12-25 (pre-release)

- Homebrew llama.cpp and user-level launchd service management.
- Model selection, verified GGUF downloads, safe reconfiguration and rollback.
- Performance tests with comparable measured history, configuration profiles, diagnostics and safe removal.
- Seventeen isolated automated tests passed. Real Apple Silicon/Metal hardware validation remains pending.
