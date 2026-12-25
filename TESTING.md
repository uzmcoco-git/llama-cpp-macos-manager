# Release validation

## Automated software tests

Run:

```sh
python3 -m unittest discover -s tests -v
python3 ./llama-service --help
python3 ./llama-service --install --dry-run --json
```

The tests isolate paths in a temporary directory and mock external commands and HTTP. They do not install Homebrew, load models, start an actual service or alter the host.

## Actual Apple Silicon Mac smoke test (pending)

Use a logged-in user session on the target Mac. Inspect any existing port 8080 service first; do not interrupt another application. Start with a well-ventilated Mac and 4K context.

1. Verify prerequisites: `uname -m`, `sw_vers`, `sysctl -n hw.memsize`, `brew --version`, `python3 --version`.
2. Run `python3 ./llama-service --install --dry-run --json`. Verify paths.
3. If no previous service exists, run `python3 ./llama-service --install unsloth/Phi-4-mini-instruct-GGUF:Q4_K_M`. If a legacy service exists, inspect and explicitly approve `--migrate` instead. No sudo.
4. `~/.local/bin/llama-service --doctor` and `--status`: confirm Metal device, healthy server, proper alias, model and port. Check `--logs`.
5. Run `--test --json`, then `--test --compare`. Record the actual measurements and compare only matching settings.
6. Test a safe profile change (`--set-profile fast`), `--status`, and `--rollback`. Verify prior context and working inference.
7. Download and switch to another preset only if desired and disk space permits: `--download-model Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF:Q4_K_M`, `--set-model Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF:Q4_K_M`.
8. Set `--idle-timeout 20`, wait until idle, confirm sleep with `--status` if supported by the server's props response, then run `--test` and confirm successful reload. Restore `--idle-timeout 300`.
9. `--stop`, `--status`, `--start`, `--status`. Check that disabled startup is persistent and start re-enables it.
10. Run `--uninstall --dry-run` to inspect scope. Do not remove the user's working setup solely to finish a release checklist. Test actual uninstall on a disposable installation or with separate authorization.
11. Report exact observed results, failures, and remaining caveats. Obtain project owner's publication approval before creating or pushing a public repository.

## Scope

The project is not considered Mac-hardware validated until steps above are carried out on the intended hardware. CI tests are not a substitute for Metal, Homebrew, real Hugging Face downloads or launchd validation.
