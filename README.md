# Local AI Assistant

Console AI assistant running a local GGUF model through `llama-cpp-python`.

## Run locally

```bash
make install-dev
make download-model
make run
```
Exit with /exit, /quit, Ctrl+C, or Ctrl+D.

Remote server
```bash
make install VENV=/root/tz/.venv
make download-model VENV=/root/tz/.venv
make run VENV=/root/tz/.venv
```