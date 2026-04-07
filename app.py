import json
import os

import chainlit as cl
import httpx
from chainlit.input_widget import Select, Switch


SYSTEM_PROMPT = """You are a local assistant running in Chainlit.
Be concise, accurate, and helpful.
If the user asks for code, provide complete runnable examples when practical.
"""

PREFERRED_MODELS = [
    "llama3.2:3b",
    "phi4-mini:3.8b",
    "qwen2.5:7b",
    "qwen3:8b",
]
FAST_MODEL_ORDER = [
    "llama3.2:3b",
    "gemma3:1b",
    "phi4-mini:3.8b",
    "qwen2.5:7b",
    "qwen3:8b",
]
SMART_MODEL_ORDER = [
    "qwen2.5:7b",
    "qwen3:8b",
    "phi4-mini:3.8b",
    "llama3.2:3b",
    "gemma3:1b",
]
DEFAULT_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:3b").strip()


class OllamaChat:
    def __init__(self) -> None:
        self.base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
        self.temperature = float(os.getenv("TEMPERATURE", "0.7"))
        self.top_p = float(os.getenv("TOP_P", "0.9"))
        self.max_tokens = int(os.getenv("MAX_NEW_TOKENS", "512"))

    def _payload(self, history: list[dict[str, str]], model: str, stream: bool) -> dict:
        return {
            "model": model,
            "stream": stream,
            "messages": [{"role": "system", "content": SYSTEM_PROMPT}, *history],
            "options": {
                "temperature": self.temperature,
                "top_p": self.top_p,
                "num_predict": self.max_tokens,
            },
        }

    async def available_models(self) -> list[str]:
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
                payload = response.json()
        except Exception:
            return PREFERRED_MODELS

        names = [item.get("name", "") for item in payload.get("models", []) if item.get("name")]
        preferred = [model for model in PREFERRED_MODELS if model in names]
        extras = [model for model in names if model not in preferred]
        return preferred + extras or PREFERRED_MODELS

    async def stream_reply(self, history: list[dict[str, str]], model: str):
        try:
            async with httpx.AsyncClient(timeout=600.0) as client:
                async with client.stream(
                    "POST",
                    f"{self.base_url}/api/chat",
                    json=self._payload(history, model=model, stream=True),
                ) as response:
                    response.raise_for_status()

                    sent_thinking = False
                    async for raw_line in response.aiter_lines():
                        line = raw_line.strip()
                        if not line:
                            continue
                        chunk = json.loads(line)
                        message = chunk.get("message", {})
                        thinking = message.get("thinking", "")
                        text = message.get("content", "")

                        if thinking and not sent_thinking:
                            sent_thinking = True
                            yield {"type": "thinking"}

                        if text:
                            yield {"type": "content", "text": text}
        except httpx.HTTPError as exc:
            raise RuntimeError(
                "Cannot reach Ollama. Make sure the Ollama app is open and the selected model is available."
            ) from exc
        except json.JSONDecodeError as exc:
            raise RuntimeError("Ollama returned an invalid response.") from exc

    async def complete_reply(self, history: list[dict[str, str]], model: str) -> str:
        try:
            async with httpx.AsyncClient(timeout=600.0) as client:
                response = await client.post(
                    f"{self.base_url}/api/chat",
                    json=self._payload(history, model=model, stream=False),
                )
                response.raise_for_status()
                payload = response.json()
                return payload.get("message", {}).get("content", "").strip()
        except httpx.HTTPError as exc:
            raise RuntimeError(
                "Cannot reach Ollama. Make sure the Ollama app is open and the selected model is available."
            ) from exc
        except json.JSONDecodeError as exc:
            raise RuntimeError("Ollama returned an invalid response.") from exc


bot = OllamaChat()


def choose_model(order: list[str], available_models: list[str]) -> str:
    for model in order:
        if model in available_models:
            return model
    return available_models[0]


def resolve_model(settings: dict, available_models: list[str]) -> str:
    preset = settings.get("preset", "fast")
    if preset == "fast":
        return choose_model(FAST_MODEL_ORDER, available_models)
    if preset == "smart":
        return choose_model(SMART_MODEL_ORDER, available_models)

    selected = settings.get("model", DEFAULT_MODEL)
    if selected in available_models:
        return selected
    return choose_model(FAST_MODEL_ORDER, available_models)


def current_settings() -> dict:
    available = cl.user_session.get("available_models", PREFERRED_MODELS)
    return cl.user_session.get(
        "settings",
        {
            "preset": "fast",
            "model": available[0],
            "streaming": False,
        },
    )


async def send_settings(available_models: list[str]):
    initial_model = DEFAULT_MODEL if DEFAULT_MODEL in available_models else available_models[0]
    settings = await cl.ChatSettings(
        [
            Select(
                id="preset",
                label="Mode",
                values=["fast", "smart", "custom"],
                initial_index=0,
            ),
            Select(
                id="model",
                label="Model",
                values=available_models,
                initial_index=available_models.index(initial_model),
            ),
            Switch(
                id="streaming",
                label="Stream Tokens",
                initial=False,
            ),
        ]
    ).send()
    cl.user_session.set("settings", settings)


@cl.on_chat_start
async def on_chat_start():
    cl.user_session.set("history", [])
    available_models = await bot.available_models()
    cl.user_session.set("available_models", available_models)
    await send_settings(available_models)

    resolved = resolve_model(current_settings(), available_models)
    await cl.Message(
        content=(
            "Local chat is ready.\n\n"
            "Open Settings to switch models. `Fast` favors responsiveness, `Smart` favors quality, and `Custom` uses the exact model you pick.\n\n"
            f"Detected Ollama models: {', '.join(available_models)}\n"
            f"Current effective model: `{resolved}`"
        )
    ).send()


@cl.on_settings_update
async def on_settings_update(settings: dict):
    cl.user_session.set("settings", settings)
    available_models = cl.user_session.get("available_models", PREFERRED_MODELS)
    resolved = resolve_model(settings, available_models)
    await cl.Message(
        content=f"Mode `{settings['preset']}` selected. Effective model: `{resolved}`."
    ).send()


@cl.on_message
async def on_message(message: cl.Message):
    history = cl.user_session.get("history", [])
    settings = current_settings()
    available_models = cl.user_session.get("available_models", PREFERRED_MODELS)
    model = resolve_model(settings, available_models)
    streaming = bool(settings["streaming"])

    history.append({"role": "user", "content": message.content})

    outgoing = cl.Message(content=f"_Thinking with {model}..._")
    await outgoing.send()

    try:
        if streaming:
            started_content = False
            async for event in bot.stream_reply(history, model=model):
                if event["type"] == "thinking":
                    if outgoing.content != f"_Thinking with {model}..._":
                        outgoing.content = f"_Thinking with {model}..._"
                        await outgoing.update()
                    continue

                if event["type"] == "content":
                    if not started_content:
                        started_content = True
                        outgoing.content = ""
                        await outgoing.update()
                    await outgoing.stream_token(event["text"])
        else:
            reply = await bot.complete_reply(history, model=model)
            outgoing.content = reply or "No response returned by the model."
            await outgoing.update()
    except Exception as exc:
        outgoing.content = f"Model error: {exc}"
        await outgoing.update()
        return

    history.append({"role": "assistant", "content": outgoing.content})
    cl.user_session.set("history", history)
