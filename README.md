# llama.cpp macOS Manager

**English** | [Türkçe](README.tr.md) · **v0.1.0 · pre-release · hardware testing pending**

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE) [![Tests](https://github.com/uzmcoco-git/llama-cpp-macos-manager/actions/workflows/tests.yml/badge.svg)](https://github.com/uzmcoco-git/llama-cpp-macos-manager/actions/workflows/tests.yml) [![Release](https://img.shields.io/github/v/release/uzmcoco-git/llama-cpp-macos-manager?include_prereleases)](https://github.com/uzmcoco-git/llama-cpp-macos-manager/releases)

[Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Test results](TEST_RESULTS.md)

## Overview

A user-level manager for local GGUF models on Apple Silicon Macs, initially tuned for an M1 MacBook Air with 8 GB unified memory. No CUDA, Ollama, OpenClaw, or root privileges required. It uses Homebrew's llama.cpp and a macOS LaunchAgent. The OpenAI-compatible API listens only on loopback.

**Validation status:** automated tests pass using isolated files and mocked Homebrew, launchd and HTTP services. Real macOS/Metal and real model-download smoke tests are still pending. This is a pre-release, not a claim of hardware-tested performance.

## Requirements

- Apple Silicon Mac, a macOS release supported by Homebrew's llama.cpp package, and your regular user session.
- [Homebrew](https://brew.sh/) and Python 3.9+ (standard library only). If Python is unavailable, install it with `brew install python`.
- Internet and sufficient disk space for the initial Homebrew and model downloads. Inference is local after download.
- For an 8 GB Mac, begin with 4K context and a compact 4-bit model. Other apps and long contexts may cause memory pressure.

## Quick start

Download or extract the project, enter its directory in Terminal, and run:

```sh
python3 ./llama-service --install
export PATH="$HOME/.local/bin:$PATH"
llama-service --status
```

The installer offers a model menu, verifies the download against the Hugging Face file's SHA-256 and size, creates the user agent, starts it, then checks API health, model alias and a short generation. No model files are bundled.

You can also choose a model directly:

```sh
python3 ./llama-service --install unsloth/Phi-4-mini-instruct-GGUF:Q4_K_M
```

Add the export line to `~/.zshrc` if desired, or use `~/.local/bin/llama-service`. A previous manually created `local.llama-server` agent is **not** overwritten. Use `--migrate` after reviewing the migration prompt. Compatible flags are retained; unsupported/custom legacy flags cause migration to stop. The legacy plist is backed up in the managed project directory; its original shared Hugging Face cache is not deleted.

## Commands

| Command | Function |
|---|---|
| `--install [MODEL]` | Install manager, llama.cpp, selected model, and user service. Re-running on a managed install replaces only the manager. |
| `--uninstall` | Ask before removing managed models, settings, logs, agent and command; preserve shared caches and Homebrew. |
| `--help`, `--version` | Complete command help and installed versions. |
| `--check` | Check available llama.cpp update using current Homebrew metadata. |
| `--update` | Update Homebrew metadata and upgrade only the llama.cpp formula; keep the previous keg where Homebrew permits. |
| `--status [--json]` | Model, context, service, API health, sleep state, version and server RSS. |
| `--test [--compare] [--json]` | Real inference performance test; stores actual results and compares matching earlier settings. |
| `--list-model` / `--list-models` | Presets and managed downloaded models. |
| `--set-model [MODEL]` | Select/download a model and change only active model selection. Other models remain. |
| `--download-model [MODEL]` | Download without switching or restarting. |
| `--remove-model [MODEL]` | Confirm removal of inactive managed model, protecting active/rollback models. |
| `--start`, `--enable` | Enable login startup and start server. |
| `--stop`, `--disable` | Stop and disable login startup until explicitly started. |
| `--restart` | Restart inactive/idle server, checking health afterwards. |
| `--logs` | Recent server output and errors. |
| `--doctor` | Diagnostic checks for platform, package, model, Metal devices and service. |
| `--config [--json]` | Show current settings. |
| `--set-context TOKENS` | Set context length. |
| `--set-params KEY=VALUE ...` | Validated GPU layers, threads, batch, micro-batch, cache, attention, idle or port settings. |
| `--set-profile fast\|balanced\|long` | Initial 2K/4K/8K profiles. Hardware validation pending. |
| `--idle-timeout SECONDS` | Enable idle memory unloading (default 300; -1 disables). Requires recent llama.cpp. |
| `--disk-usage [--json]` | Managed model sizes and unique model bytes. |
| `--export-config FILE`, `--import-config FILE` | Export/import validated settings without transferring weights. |
| `--rollback` | Restore previous settings and binary if that Homebrew keg remains available. |
| `--dry-run` | Preview a requested operation without writing, downloading or starting a process. |
| `--self-update` | **Reserved, disabled** until a trusted release URL/checksum exists. |
| `--migrate` | Explicitly adopt a compatible older LaunchAgent. |

Legacy commands such as `llama-service model`, `start`, `stop`, and `update` are also accepted.

## Configuration

The default is Phi-4 Mini Instruct Q4_K_M. Presets also include MiniCPM5 2B, Qwen3.5 2B, Granite 4.2 3B, and Qwen2.5-Coder 1.5B. Select any public, single-file, root-level GGUF using `OWNER/REPO:QUANT`.

```sh
llama-service --list-model
llama-service --set-model
llama-service --download-model openbmb/MiniCPM5-2B-GGUF:Q4_K_M
llama-service --set-model openbmb/MiniCPM5-2B-GGUF:Q4_K_M
```

The API alias stays `local-model` on new installations; migration keeps the old alias. Models are downloaded by exact quantization suffix from a pinned commit, checksummed before use, and kept in a project-specific directory. Private/gated, sharded and ambiguous GGUF files are not supported in this release. Some published models require substantial memory for weights plus KV cache; not all models will fit every Mac.

- Command: `~/.local/bin/llama-service`
- Agent: `~/Library/LaunchAgents/local.llama-server.plist`
- Config, previous config, model index, verified GGUF weights, history and logs: `~/Library/Application Support/llama-service/`
- Homebrew package lives in its usual prefix and is not deleted by this manager.

Service configuration is generated from validated data; no arbitrary shell strings or imported commands are executed. The manager checks whether the server is idle before replacing a running configuration, uses a lock to prevent overlapping manager operations, and checks the new server. A failed reconfiguration restores the preceding service files and attempts to restart the previous loaded state. Homebrew upgrades are best-effort recoverable while the retained old binary and dependencies still exist. Power loss or manually removed Homebrew dependencies may require recovery. Use `--logs` and `--doctor` if the server is not ready.

## Performance

```sh
llama-service --set-profile balanced
llama-service --test
llama-service --test --compare --json
llama-service --test --prompt 2048 --generate 64
llama-service --idle-timeout 300
llama-service --set-params threads=4 batch=256 ubatch=128
```

Benchmarks use a synthetic tokenized input (1,024 input / 64 output by default), an uncached timed completion, and a warmup. Actual prompt and generation counts are verified. Comparisons require an identical model SHA-256, settings and token counts. Benchmark RSS is a post-test **process resident-memory measurement**, not peak Metal or GPU usage. No invented reference speed or temperature is shown. Ensure other clients are idle while benchmarking; a new client could still submit a request during the run.

Idle sleep is provided by llama.cpp's [native sleep-on-idle option](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md#sleeping-on-idle). A new inference request automatically reloads the model. The manager checks support before applying the flag. The 2K/4K/8K profiles are starting points, not verified optimal settings.

## Local API and clients

Set an OpenAI-compatible local provider:

```yaml
name: Local Mac
version: 1.0.0
schema: v1
models:
  - name: Local llama.cpp
    provider: openai
    model: local-model
    apiBase: http://127.0.0.1:8080/v1
    apiKey: local
    roles:
      - chat
    defaultCompletionOptions:
      contextLength: 4096
      maxTokens: 1024
```

Match the alias, port and context to `--status`. Do not expose the unauthenticated loopback server to your LAN or the internet. Other local programs can access it; local-only does not mean authenticated.

## Troubleshooting

Run `llama-service --doctor`, `llama-service --status`, and `llama-service --logs`. Use `--rollback` if a configuration change failed. Do not replace a busy service.

## Uninstall

```sh
llama-service --uninstall
```

Review the displayed paths and confirm removal. Managed models, settings, logs, service and command are removed; shared caches and Homebrew are preserved. Use `--uninstall --dry-run` to preview.

## Tests

```sh
python3 -m unittest discover -s tests -v
python3 ./llama-service --help
python3 ./llama-service --install --dry-run --json
```

See [TESTING.md](TESTING.md) for an actual Mac test checklist before release. The public v0.1.0 pre-release is available. Self-update is intentionally disabled pending a trusted integrity mechanism.

See [TEST_RESULTS.md](TEST_RESULTS.md) for the automated and hardware validation status.

## Related projects and upstream

- [llama.cpp](https://github.com/ggml-org/llama.cpp)
- [General Linux manager](https://github.com/uzmcoco-git/llama-cpp-linux-manager)
- [Fedora NVIDIA MX150 version](https://github.com/uzmcoco-git/llama-cpp-cuda-mx150)

## License

Management code: [MIT License](LICENSE). llama.cpp and model weights retain their own licenses.
