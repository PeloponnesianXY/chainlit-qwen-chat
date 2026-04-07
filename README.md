# Local Chainlit Qwen Chat

Minimal Chainlit UI for chatting with local Ollama models through Chainlit.

## What this includes

- Chainlit chat app in `app.py`
- Custom UI styling in `public/style.css`
- Ollama-backed local chat with presets and a UI model selector

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Install Ollama and make sure you have at least one supported model such as `llama3.2:3b`, `phi4-mini:3.8b`, `qwen2.5:7b`, or `qwen3:8b`.
4. Copy `.env.example` to `.env` if you want to override the default model or Ollama URL.
5. Start the app:

```bash
set DEBUG=false
chainlit run app.py --port 8001
```

Or on Windows, double-click:

```bash
start-chainlit.bat
```

The Windows launcher will:

- check whether Ollama is already running on `127.0.0.1:11434`
- start Ollama automatically if needed
- launch the Chainlit UI on `http://localhost:8001`
- print friendly startup messages so the user knows what is happening

## Notes

- Default Ollama URL is `http://localhost:11434`.
- Default model is `llama3.2:3b`.
- Some Windows environments set `DEBUG=release`, which breaks Chainlit startup. The launcher works around this by setting `DEBUG=false` for the app process.
- Use the Chainlit settings UI to switch between `Fast`, `Smart`, and `Custom`.
- The model list is fetched from your local Ollama instance at startup.
- `qwen3:8b` may spend a long time in a reasoning phase before visible output.
