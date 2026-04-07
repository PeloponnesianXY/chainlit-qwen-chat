# Local Qwen Chat

This Chainlit app talks to your local Ollama models.

## Before you start

Make sure Ollama is running locally and that you have a supported model available in Ollama.

Example:

```env
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2:3b
MAX_NEW_TOKENS=512
TEMPERATURE=0.7
TOP_P=0.9
```

## Run

```bash
chainlit run app.py
```
