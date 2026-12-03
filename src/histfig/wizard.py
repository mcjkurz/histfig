"""Interactive setup: a few questions, then writes data/config.toml. Safe to re-run.

Only values you already have are offered as [defaults]; nothing is suggested
for you (no example models or URLs pre-filled). Any model name and any address can
be used: names a service doesn't list are only questioned, never refused.
"""

from __future__ import annotations

import asyncio
import os
from pathlib import Path

from histfig.config import (
    OLLAMA_URL,
    OPENROUTER_URL,
    Config,
    load_config,
    save_config,
    suggested_prefixes,
)
from histfig.providers.chat import available_models as fetch_models
from histfig.providers.chat import model_available, similar

# (id, label, provider, base_url — None means "ask")
CHAT_SERVICES = [
    ("openrouter", "OpenRouter — one API key, many models (https://openrouter.ai)", "openai_compatible", OPENROUTER_URL),
    ("ollama", "Ollama — local models, free and private (https://ollama.com)", "ollama", OLLAMA_URL),
    ("other", "Another OpenAI-compatible API (OpenAI, LM Studio, vLLM, …)", "openai_compatible", None),
]
LOCAL = ("local", "sentence-transformers — runs inside HistFig (needs `uv sync --extra local`)",
         "sentence_transformers", "")
EMBED_SERVICES = CHAT_SERVICES + [LOCAL]
RERANK_SERVICES = [  # Ollama has no reranking API
    CHAT_SERVICES[0],
    ("other", "Another API with /rerank (Cohere, Jina, vLLM, llama.cpp, …)", "openai_compatible", None),
    LOCAL,
]
MODEL_HINTS = {  # (service, kind); kind None = any
    ("openrouter", "embedding"): "Embedding models are listed at https://openrouter.ai/models?output_modalities=embeddings",
    ("openrouter", "rerank"): "Reranker models include qwen/qwen3-reranker-8b and cohere/rerank-v3.5.",
    ("openrouter", None): "Model names are listed at https://openrouter.ai/models (e.g. vendor/model-name).",
    ("ollama", None): "Run `ollama list` to see your installed models (`ollama pull <name>` to get one).",
    ("local", "rerank"): "Use a Hugging Face cross-encoder name (e.g. BAAI/bge-reranker-v2-m3).",
    ("local", None): "Use a Hugging Face model name (owner/model-name).",
}


def ask(prompt: str, default: str = "", required: bool = False) -> str:
    suffix = f" [{default}]" if default else ""
    while True:
        answer = input(f"{prompt}{suffix}: ").strip() or default
        if answer or not required:
            return answer
        print("  This one is required.")


def ask_int(prompt: str, default: int, minimum: int, maximum: int | None = None) -> int:
    if maximum is not None:
        default = min(default, maximum)
    while True:
        answer = ask(prompt, str(default))
        if answer.isdigit() and int(answer) >= minimum and (maximum is None or int(answer) <= maximum):
            return int(answer)
        print(f"  Please enter a whole number from {minimum} to {maximum}." if maximum is not None
              else f"  Please enter a whole number ≥ {minimum}.")


def yes(prompt: str, default: bool = True) -> bool:
    answer = input(f"{prompt} ({'Y/n' if default else 'y/N'}): ").strip().lower()
    return default if not answer else answer.startswith("y")


def choose(services: list[tuple], current: str) -> str:
    for i, (sid, label, *_) in enumerate(services, start=1):
        print(f"  {i}. {label}{'  (current)' if sid == current else ''}")
    default = next((str(i) for i, s in enumerate(services, 1) if s[0] == current), "1")
    while True:
        answer = ask("Choose a number", default)
        if answer.isdigit() and 1 <= int(answer) <= len(services):
            return services[int(answer) - 1][0]
        print("  Please enter one of the numbers above.")


def service_of(section) -> str:
    if section.provider == "ollama":
        return "ollama"
    if section.provider == "sentence_transformers":
        return "local"
    return "openrouter" if section.base_url.rstrip("/") == OPENROUTER_URL else "other"


def ask_key(section, sid: str) -> None:
    """A key, the name of an environment variable holding one, or none (local servers)."""
    current = ("keep the current key" if section.api_key else
               f"keep reading ${section.api_key_env}" if section.api_key_env else "use no key")
    key = input(f"API key — paste it, type $NAME to read it from an environment variable, "
                f"or press Enter to {current}: ").strip()
    if key.startswith("$") and len(key) > 1:
        section.api_key, section.api_key_env = "", key[1:]
    elif key:
        section.api_key, section.api_key_env = key, ""
    if section.api_key_env and not section.api_key and not os.environ.get(section.api_key_env):
        print(f"  Note: ${section.api_key_env} is not set in this shell right now.")
    if sid == "openrouter" and not (section.api_key or section.api_key_env):
        print("  Note: OpenRouter needs a key (https://openrouter.ai/keys).")


def available_models(section, sid: str, kind: str, key: str) -> list[str] | None:
    """The provider's model ids, or None if they can't be listed (then names aren't checked)."""
    if sid == "local":
        return None
    try:
        return asyncio.run(fetch_models(section.base_url, key, kind))
    except Exception as e:
        print(f"  Could not get the model list from {section.base_url} ({e}).")
        if sid == "ollama":
            print("  Is Ollama running? The model name won't be checked.")
        else:
            print("  The model name won't be checked.")
        return None


def ask_model(section, sid: str, default: str, kind: str, key: str) -> str:
    models = available_models(section, sid, kind, key)
    while True:
        name = ask("Model name", default, required=True)
        if not models or model_available(name, models):
            return name
        print(f"  '{name}' is not in the model list of {section.base_url}.")
        matches = similar(name, models)
        if matches:
            print("  Did you mean: " + ", ".join(matches))
        if sid == "ollama":
            print(f"  To download it, run: ollama pull {name}")
        if yes(f"  Use '{name}' anyway?", default=False):
            return name
        # Pre-fill the obvious fix: the same name with a vendor prefix, or the only match.
        exact = [m for m in matches if m.lower().endswith("/" + name.lower())]
        default = exact[0] if exact else (matches[0] if len(matches) == 1 else "")


def setup_service(section, services: list[tuple], shared=None, kind: str = "chat") -> bool:
    """Ask for service, URL, key and model. Returns True if the model changed. shared: the chat
    settings, whose key the embedding model and the reranker can use."""
    current = service_of(section)
    sid = choose(services, current)
    _, _, provider, url = next(s for s in services if s[0] == sid)
    switched = sid != current
    section.provider = provider
    key = ""

    if url is None:
        what = "HistFig adds /rerank to it" if kind == "rerank" else "usually ends in /v1"
        section.base_url = ask(f"Base URL of the API ({what})", "" if switched else section.base_url,
                               required=True)
    else:
        section.base_url = url

    if provider == "ollama":
        section.api_key, section.api_key_env = "", ""
    elif provider == "openai_compatible":
        if switched:
            section.api_key, section.api_key_env = "", ""
        same_as_chat = (shared is not None and shared.provider == section.provider
                        and shared.base_url.rstrip("/") == section.base_url.rstrip("/"))
        if same_as_chat and yes("Use the same API key as the chat model?"):
            # No key of its own: it then always uses the chat model's key (Config.embedding_key)
            section.api_key, section.api_key_env = "", ""
            key = shared.resolved_key()
        else:
            ask_key(section, sid)
    key = key or section.resolved_key()  # the chat key only ever goes to the chat model's service

    hint = MODEL_HINTS.get((sid, kind)) or MODEL_HINTS.get((sid, None))
    if hint:
        print(f"  {hint}")
    old_model = section.model
    section.model = ask_model(section, sid, "" if switched else section.model, kind, key)
    return section.model != old_model


def run_wizard(data_dir: Path) -> Config:
    existing = load_config(data_dir)
    cfg = existing or Config()
    print("HistFig setup. Press Enter to keep a value shown in [brackets]; Ctrl+C cancels.")
    if existing:
        print(f"Editing {data_dir / 'config.toml'}")

    print("\n== 1/4  Chat model (writes the answers) ==")
    setup_service(cfg.chat, CHAT_SERVICES)

    print("\n== 2/4  Embedding model (finds the relevant passages) ==")
    e = cfg.embedding
    if setup_service(e, EMBED_SERVICES, shared=cfg.chat, kind="embedding"):
        e.query_prefix, e.document_prefix = suggested_prefixes(e.model)
        if e.query_prefix or e.document_prefix:
            print("  Using the recommended query/document prefixes for this model.")

    print("\n== 3/4  Reranker (optional: puts the passages that best answer the question first) ==")
    cfg.rerank.enabled = yes("Use a reranker? More precise, a little slower and costlier", cfg.rerank.enabled)
    if cfg.rerank.enabled:
        setup_service(cfg.rerank, RERANK_SERVICES, shared=cfg.chat, kind="rerank")

    print("\n== 4/4  Passages (how texts are split up) ==")
    cfg.chunking.chunk_size = ask_int("Characters per passage", cfg.chunking.chunk_size, 100)
    cfg.chunking.overlap = ask_int("Overlap between passages (characters)", cfg.chunking.overlap, 0,
                                   maximum=cfg.chunking.chunk_size // 2 - 1)

    for problem in cfg.validate():
        print(f"Warning: {problem}")
    path = save_config(cfg, data_dir)
    print(f"\nSaved {path} (you can also edit it by hand).")
    return cfg
