# llama.cpp macOS Manager

**English** | [Türkçe](README.tr.md) · **v0.3.0 · pre-release candidate · hardware testing pending**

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
| `--test [--json]` | Real inference performance test; automatically compares the latest matching recorded benchmark. |
| `--list-model [--json]` | Presets, downloaded models, size, recorded SHA-256, and total unique managed storage. |
| `--set-model [MODEL]` | Select/download a model and change only active model selection. Other models remain. |
| `--download-model [MODEL]` | Download without switching or restarting. |
| `--remove-model [MODEL]` | Confirm removal of inactive managed model, protecting active/rollback models. |
| `--start` / `--stop` | Start or stop the current server without changing login startup. |
| `--enable` / `--disable` | Enable or disable login startup without changing the current runtime. |
| `--restart` | Restart inactive/idle server, checking health afterwards. |
| `--logs` | Recent server output and errors. |
| `--doctor` | Diagnostic checks for platform, package, model, Metal devices and service. |
| `--config [--json]` | Show complete configuration. |
| `--get-params [--json]` | Show editable runtime parameters. |
| `--set-params KEY=VALUE ...` | Validated GPU layers, threads, batch, micro-batch, cache, attention, idle or port settings. |
| `--reset-params` | Restore default inference tunables; preserve model, alias and port. |
| `--set-profile fast\|balanced\|long` | Initial 2K/4K/8K profiles. Hardware validation pending. |
| `--export-config FILE`, `--import-config FILE` | Export/import validated settings without transferring weights. |
| `--rollback` | Restore previous settings and binary if that Homebrew keg remains available. |
| `--dry-run` | Preview a requested operation without writing, downloading or starting a process. |
| `--self-update` | Verify pinned GitHub source and ask before replacing only the installed manager. |
| `--migrate` | Explicitly adopt a compatible older LaunchAgent. |

From v0.3.0, use one documented long-form command (beginning with `--`) at a time. Previous CLI aliases and separate context/idle/storage switches have been removed. Use `--help` for the grouped command list.

## Configuration

The default is Phi-4 Mini Instruct Q4_K_M. Presets also include MiniCPM5 2B, Qwen3.5 2B, Granite 4.2 3B, and Qwen2.5-Coder 1.5B. Select any public, single-file, root-level GGUF using `OWNER/REPO:QUANT`.

```sh
llama-service --list-model
llama-service --list-model --json
llama-service --set-model
llama-service --download-model openbmb/MiniCPM5-2B-GGUF:Q4_K_M
llama-service --set-model openbmb/MiniCPM5-2B-GGUF:Q4_K_M
```

Model listing includes actual managed file sizes with the SHA-256 recorded and verified at download. It checks the current cache file/header/size without rehashing the entire GGUF; missing or invalid files are marked not downloaded and excluded from the total. Shared SHA-256 weights count only once. Full SHA-256 verification is performed before benchmarking. JSON output is `{"models":[...],"unique_model_bytes":N}`.

The API alias stays `local-model` on new installations; migration keeps the old alias. Models are downloaded by exact quantization suffix from a pinned commit, checksummed before use, and kept in a project-specific directory. Private/gated, sharded and ambiguous GGUF files are not supported in this release. Some published models require substantial memory for weights plus KV cache; not all models will fit every Mac.

- Command: `~/.local/bin/llama-service`
- Login registration (only when enabled): `~/Library/LaunchAgents/local.llama-server.plist`
- Canonical runtime agent: `~/Library/Application Support/llama-service/agent.plist`
- Config, previous config, model index, verified GGUF weights, history and logs: `~/Library/Application Support/llama-service/`
- Homebrew package lives in its usual prefix and is not deleted by this manager.

Service configuration is generated from validated data; no arbitrary shell strings or imported commands are executed. The manager checks whether the server is idle before replacing a running configuration, uses a lock to prevent overlapping manager operations, and checks the new server. A failed reconfiguration restores the preceding service files and attempts to restart the previous loaded state. Homebrew upgrades are best-effort recoverable while the retained old binary and dependencies still exist. Power loss or manually removed Homebrew dependencies may require recovery. Use `--logs` and `--doctor` if the server is not ready.

### Runtime and login startup

As of v0.2.0:

```sh
llama-service --start
llama-service --disable  # server remains loaded now; no automatic start next login
llama-service --stop     # stop now; keep login startup disabled
llama-service --enable   # register next-login startup; server remains stopped now
llama-service --status
```

The canonical plist is kept outside LaunchAgents and bootstrapped explicitly. The login plist is registered only when startup is enabled. Status reports `service_loaded` and `login_startup` independently. A v0.1.0 installation's previous startup setting, including a legacy disabled launchd override, is preserved during conversion. Merely replacing the manager script does not change or restart the service. Lifecycle tests use a simulation; actual login/logout and bootstrap behavior require a real Mac test. To intentionally keep the old combined operation, run `llama-service --enable && llama-service --start` or `llama-service --stop && llama-service --disable`.

### Parameter management

```sh
llama-service --get-params --json
llama-service --set-params context=4096 threads=4 batch=256 ubatch=128
llama-service --reset-params
```

Set `idle_seconds=-1` to disable idle sleep, or choose a positive number of seconds. Context length is adjusted with `--set-params context=N`.

Editable keys: `context`, `gpu_layers`, `threads`, `batch`, `ubatch`, `cache_k`, `cache_v`, `flash_attn`, `idle_seconds`, `port`. Reset restores 4K context, 99 GPU layers, 4 threads, 256/128 batch sizes, q8_0 caches, flash attention on and 300-second idle sleep; model, API alias and port are kept. Running, idle services are health-checked and rolled back on failure. Stopped servers remain stopped.

### Update the manager itself

```sh
llama-service --self-update
```

The fixed official repository's GitHub HTTPS API resolves main once and returns the exact file at that commit. The Git blob SHA-1, size and Python syntax are checked. Downgrades, foreign files and symbolic links are refused. The source is shown and confirmation is required before atomically replacing the installed manager; downloaded Python is not executed. This is consistency with GitHub metadata, not an independent signature or source audit. Homebrew, services, models and settings are untouched. To first migrate from v0.1.0 (where self-update was disabled), download the current released package and run `python3 ./llama-service --install`; the existing managed install is refreshed without restarting.

## Performance

```sh
llama-service --set-profile balanced
llama-service --test
llama-service --test --json
llama-service --test --prompt 2048 --generate 64
llama-service --set-params idle_seconds=300
llama-service --set-params threads=4 batch=256 ubatch=128
```

Benchmarks use a synthetic tokenized input (1,024 input / 64 output by default), an uncached timed completion, and a warmup. Actual prompt and generation counts are verified. The cached model is rehashed before measurement and the configured backend is checked (Metal device availability for offload). The API alias and, when exposed by the server, the model path are checked before and after the timed run; parameter or weight-file changes invalidate the result. Benchmark history is bounded to 10 MiB; archive it before adding new results if full. Automatic comparisons require the same verified model SHA-256, settings, configured backend, Mac model/memory and token counts; builds may differ. Older v0.1.0 records are retained but excluded as baselines because their verification fields differ. No percentage is invented. Benchmark RSS is a post-test **process resident-memory measurement**, not peak Metal or GPU usage. No invented reference speed or temperature is shown. Ensure other clients are idle while benchmarking; a new client could still submit a request during the run.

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

See [TESTING.md](TESTING.md) for an actual Mac test checklist before release. The public v0.1.0 and v0.2.0 pre-releases are available; v0.3.0 is a candidate awaiting publication approval and Mac hardware tests.

See [TEST_RESULTS.md](TEST_RESULTS.md) for the automated and hardware validation status.

## Related projects and upstream

- [llama.cpp](https://github.com/ggml-org/llama.cpp)
- [General Linux manager](https://github.com/uzmcoco-git/llama-cpp-linux-manager)
- [Fedora NVIDIA MX150 version](https://github.com/uzmcoco-git/llama-cpp-cuda-mx150)

## License

Management code: [MIT License](LICENSE). llama.cpp and model weights retain their own licenses.
