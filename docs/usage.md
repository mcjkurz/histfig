# Using HistFig

[← Back to the README](../README.md)

- [Settings](#settings)
- [Prompts](#prompts)
- [Searching the documents](#searching-the-documents)
- [Backups](#backups)
- [Sharing a read-only server](#sharing-a-read-only-server)

## Settings

Everything is set on the **Settings** page and takes effect immediately. You can also run
`uv run histfig setup` to set it up in the terminal. Settings are saved in `data/config.toml`, a
plain text file you can edit by hand (then restart HistFig):

```toml
[chat]
provider = "openai_compatible"           # or "ollama"
base_url = "https://openrouter.ai/api/v1"
model = "vendor/model-name"
api_key = ""                             # paste a key here, or…
api_key_env = ""                         # …name an environment variable holding it
history_messages = 20                    # earlier messages sent along as context

[embedding]
provider = "openai_compatible"           # or "ollama", "sentence_transformers"
base_url = "https://openrouter.ai/api/v1"
model = "qwen/qwen3-embedding-4b"        # uses the chat key when both use the same service
batch_size = 16                          # passages per request
query_prefix = ""                        # some models need these; filled in for known ones
document_prefix = ""

[rerank]                                 # optional
enabled = false
provider = "openai_compatible"           # any API with /rerank, or "sentence_transformers"
base_url = "https://openrouter.ai/api/v1"
model = "qwen/qwen3-reranker-8b"
candidates = 20                          # passages found by search that the reranker orders

[chunking]
chunk_size = 1000                        # per passage, in Chinese characters (3 letters = 1)
overlap = 150

[retrieval]
top_k = 5                                # passages given to the model per question
min_similarity = 0.2
agent_steps = 5                          # agent search: rounds of looking things up
remove_duplicates = true                 # leave out passages that repeat a better one
duplicate_similarity = 0.95              # how similar counts as a repeat (1 = identical text only)
```

**Any address and any model name** can be used, such as a local server without an API key, or a
model the provider doesn't list. A name the provider doesn't list gets a warning with suggestions,
in case it's a typo, and is saved anyway.

**Changing the embedding model?** Vectors from different models can't be compared, so each figure
remembers the model it was built with. After a change, use **Rebuild all figures** in Settings, or
**Rebuild index** on a figure's page. Both also apply new passage sizes. Until then, search uses
keywords only.

## Prompts

The prompt tells the model how to play a figure.

- **General prompts** (Settings page) work for every figure. One of them is the default.
- **Figure prompts** (on a figure's page) are only for that figure. There you can also choose which
  prompt new conversations with that figure start with.
- **Per conversation:** pick a prompt under **⚙ Options** in the chat.

Prompts can use `{name}`, `{years}`, `{description}` and `{persona}` (the figure's persona notes),
so one general prompt works for every figure. **Reset to built-in** restores the original text,
which lives in `src/histfig/prompts.py`.

## Searching the documents

Under **⚙ Options → Documents** in the chat:

- **Simple search** (the default): the passages that best match the question go to the model with it.
- **Agent search:** the model looks things up itself before it answers. It can **search** by meaning
  and keywords, **find_text** for exact words (alternatives separated by `|`, e.g. `阿Q|Ah Q`),
  **read_around** a passage, and **finish** with the passages to answer from. For a greeting, it
  may look up nothing. The steps are shown above the answer and included in exports.
  - It's slower: it makes up to 5 rounds of model calls (**Agent search steps** in Settings).
  - The model must support tool calling. If it doesn't, HistFig says so and uses simple search.
- **Don't use:** chat without the documents.

Answers mark what comes from a passage with its number, like a footnote; click it to see the
passage. **Immersive** hides the numbers, sources, research steps and thinking, so the chat reads
like a plain conversation.

## Backups

**Settings → Download backup** saves one `.zip` with all figures, documents (and their passages),
conversations, prompts and settings. API keys are left out, so it's safe to keep or pass on.

**Restore backup** replaces everything in this HistFig with the backup's contents. It works in any
copy of HistFig, and the API keys already set up there are kept. The backup is checked completely
before anything changes, and the data it replaces is kept in `data/previous/` until the next restore.

On your own computer, copying the `data/` folder while HistFig is stopped works as a backup too.

## Sharing a read-only server

To let others (students, a class, a website audience) talk to figures you prepared without letting
them change anything:

1. Prepare everything as usual: figures, documents, prompts, models and API key. Do it on the
   server, or on your computer and then restore a backup of it on the server.
2. Start it locked:

   ```bash
   uv run histfig serve --public --host 0.0.0.0 --no-browser
   ```

**What visitors can do:**
- **Chat** and choose a prompt.
- **Change their options:** temperature, passages per question and "show thinking".
- **Pick a model,** but only one you added under **Settings → Chat model → Models**.
- **See only their own conversations,** per browser.

They can't see settings or the API key, and can't edit figures, documents or prompts.

Limits, in `data/config.toml`:

```toml
[public]
keep_days = 14                  # visitors' conversations unused this long are deleted
messages_per_hour = 30          # per visitor, to protect your API budget
messages_per_hour_per_ip = 600  # per IP address, for everyone behind it together (0 = no limit)
```

The per-IP limit stops someone who keeps clearing the cookie to count as a new visitor. Everyone on
one network, such as a class on a school's Wi-Fi, usually shares one IP address, so raise it for a
large group.

To change something, stop the server, start it without `--public`, make the changes, and restart it
with `--public`. Your own conversations are never shown to visitors or deleted.

**HTTPS:** put a web server in front, e.g. [Caddy](https://caddyserver.com) with this `Caddyfile`,
and start HistFig without `--host 0.0.0.0`, so only Caddy can reach it:

```
histfig.example.org {
    reverse_proxy localhost:8000
}
```

HistFig then sees the visitors' real addresses. If the web server runs on another machine, set the
environment variable `FORWARDED_ALLOW_IPS` to that machine's address; otherwise all visitors count
as one IP.
