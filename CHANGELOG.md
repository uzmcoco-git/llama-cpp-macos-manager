# Changelog

## 0.3.0 — pre-release candidate

- Unified concise, grouped command help across managers; only documented long options accepted. Positional and abbreviated commands are rejected.
- Removed redundant `--compare`, `--list-models`, `--set-context`, `--idle-timeout` and `--disk-usage`. Use automatic `--test`, `--list-model`, and `--set-params context=N idle_seconds=N`.
- Model listing now includes size, recorded SHA-256 and unique managed storage (deduplicated by digest; missing/invalid files excluded). Listing does not rehash entire files; benchmark verification still does.
- Existing v0.2.0 service, settings, model storage and update behavior remain unchanged. CLI syntax is intentionally streamlined.

## [0.2.0](https://github.com/uzmcoco-git/llama-cpp-macos-manager/releases/tag/v0.2.0) — 2026-12-25 (pre-release)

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
