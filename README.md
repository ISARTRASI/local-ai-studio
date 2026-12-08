# Local AI Studio

A small localhost chat interface for Ollama. A Python HTTP server serves the web UI and forwards chat requests to a local Ollama instance. No cloud API key is required. This is a prototype, not a hosted service.

## Quick start

Requires Python 3 and [Ollama](https://ollama.com/download) running locally. From this directory:

```sh
ollama pull qwen3:4b
python3 server.py
```

Open <http://127.0.0.1:8765> and select the installed model. Chat history stays in the open page and is cleared on reload.

## Checks

```sh
python3 -m unittest discover -s tests -v
```

Three HTTP smoke tests verify the home page, unknown paths and invalid model requests. They run without Ollama. Model inference and response quality must be checked separately with Ollama running.

- `server.py`: localhost HTTP gateway.
- `web/index.html`: browser chat interface.
- `tests/test_server.py`: smoke tests.

Do not expose the HTTP server to the internet. This prototype does not execute agent commands or read project files.
