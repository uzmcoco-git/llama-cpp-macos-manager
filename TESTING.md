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
4. `--list-model --json` should show the downloaded model size, recorded SHA-256 and unique storage. Then `~/.local/bin/llama-service --doctor` and `--status`: confirm Metal device, healthy server, proper alias, model and port. Check `--logs`.
5. Run `--test --json`, then `--test`. Confirm automatic comparison on matching measurements and no comparison after changing inference settings.
6. Test a safe profile change (`--set-profile fast`), `--status`, and `--rollback`. Verify prior context and working inference.
7. Download and switch to another preset only if desired and disk space permits: `--download-model Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF:Q4_K_M`, `--set-model Qwen/Qwen2.5-Coder-1.5B-Instruct-GGUF:Q4_K_M`.
8. Set `--set-params idle_seconds=20`, wait until idle, confirm sleep with `--status` if supported by the server's props response, then run `--test` and confirm successful reload. Restore `--set-params idle_seconds=300`.
9. Verify current runtime/login independence on a disposable/quiescent service: `--disable` while loaded, `--stop` (login stays disabled), `--enable` while stopped (runtime stays stopped), `--start` (login stays enabled). Disable while active, log out/in, confirm it stays stopped, manually start while disabled; then test enabled login with a real logout/login. Restore original startup/runtime state. For an old v0.1.0 stopped/disabled service, refresh the manager and verify start preserves disabled login startup.
10. Verify `--get-params --json`, controlled `--set-params threads=4`, `--reset-params` (model, alias, port unchanged) and original settings restoration using rollback or export/import. Inspect `--self-update --dry-run`; after candidate publication, test the verified download and approval/cancellation with a disposable installed copy.
11. Run `--uninstall --dry-run` to inspect scope. Do not remove the user's working setup solely to finish a release checklist. Test actual uninstall on a disposable installation or with separate authorization.
12. Report exact observed results, failures, and remaining caveats. Obtain project owner's publication approval before creating or pushing a public repository.

## Scope

The project is not considered Mac-hardware validated until steps above are carried out on the intended hardware. CI tests are not a substitute for Metal, Homebrew, real Hugging Face downloads or launchd validation.
