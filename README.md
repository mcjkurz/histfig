# HistFig

Chat with historical figures, grounded in their own writings — running on your own computer.

You create a *figure* (say, Lu Xun or Mary Wollstonecraft), upload their texts
(**txt, md, pdf, docx**), and HistFig splits them into passages, turns each passage into a
vector with an embedding model, and stores everything in a local database. When you ask a
question, the most relevant passages are retrieved and given to a language model, which
answers in the figure's voice. Every answer shows the passages it was based on.

![Chatting with Lu Xun: the agent's research steps, then an answer with numbered citations of his writings; conversations on the left, options on the right](docs/images/chat-lu-xun.png)

Everything (settings, database, uploaded files, conversations) lives in the `data/` folder.

> The older version of HistFig is kept in the
> [`legacy` branch](https://github.com/mcjkurz/histfig/tree/legacy).

## What you need

- **Python 3.11 or newer**
- **[uv](https://docs.astral.sh/uv/getting-started/installation/)** (recommended) — installs the right dependencies on Windows, macOS and Linux
- **Models**, one of:
  - an **[OpenRouter](https://openrouter.ai)** API key (the default; many chat and embedding models)
  - **[Ollama](https://ollama.com)** for fully local, free models (`ollama pull <model>`)
  - any other **OpenAI-compatible API** (OpenAI, LM Studio, vLLM, …) and its API key
  - optionally **sentence-transformers** to compute embeddings inside HistFig without any server
    (install with `uv sync --extra local`; downloads PyTorch, ~2 GB)

You can mix them, e.g. an API for chat and Ollama for embeddings.

## Quick start

```bash
git clone https://github.com/mcjkurz/histfig.git histfig
cd histfig
uv sync            # install dependencies
uv run histfig     # starts HistFig and opens it in your browser
```

The first time, the browser opens on the **Settings** page. Choose:

1. the **chat model**: OpenRouter, Ollama or another OpenAI-compatible API, its API key, and the model name;
2. the **embedding model**: the same choices, plus sentence-transformers running inside HistFig;
3. optionally a **reranker**: OpenRouter, another API with a `/rerank` endpoint, or sentence-transformers.

Any address and any model name can be used: a local server without an API key, a model the
provider doesn't list. Click **Save changes** at the bottom (a name the provider doesn't list gets a
warning with suggestions, in case it is a typo) and **Test connections**. Then create a figure (optionally with a portrait: an image file or a link to one, which is downloaded and kept locally), upload texts, and start chatting.

### Windows

Install uv in PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

then run the same `uv sync` / `uv run histfig` commands in a new terminal.

### macOS / Linux

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### GitHub Codespaces (nothing to install)

A codespace is a computer in the cloud that GitHub runs for you; you use it in your web browser.
Personal GitHub accounts include a free monthly allowance. Codespaces have no GPU, so use an online
model service such as OpenRouter (not Ollama).

1. **Create the codespace.** On the repository page, click the green **Code** button → the
   **Codespaces** tab → **Create codespace on main**. An editor opens in your browser. Wait until the
   setup in the terminal at the bottom has finished (it installs everything; the first time takes a
   few minutes).
2. **Start HistFig.** In the terminal, type:

   ```bash
   uv run histfig
   ```

3. **Open it.** A message appears: *Your application running on port 8000 is available*. Click
   **Open in Browser**. (Missed it? Open the **Ports** tab next to the terminal and click the globe
   icon next to port 8000.) HistFig opens on its **Settings** page.
4. **Choose the models.** Pick **OpenRouter** for the chat model and for the embedding model, paste
   your API key, and choose the models with **Browse models…**. Click **Save changes** at the
   bottom, then **Test connections**.
5. **Start working:** create a figure, upload texts, chat.

**Stopping and coming back.** Press <kbd>Ctrl</kbd>+<kbd>C</kbd> in the terminal to stop HistFig.
The codespace itself stops after about 30 minutes without use. To continue later, open
[github.com/codespaces](https://github.com/codespaces), click your codespace, and run
`uv run histfig` again (steps 2–3). Everything you made is still there.

**Keep a backup.** GitHub deletes codespaces that stay unused for a while (30 days by default), and
your data is not saved in the repository. So use **Settings → Download backup** now and then. In a
new codespace, **Restore backup** brings everything back (see [Backups](#backups)).

The address of a codespace only works for you (you are signed in to GitHub). To let students use
your figures, see [Sharing a read-only server](#sharing-a-read-only-server).

### Without uv

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -e .
histfig
```

## Starting and stopping

- **Start:** open a terminal in the HistFig folder and run `uv run histfig`. Keep that terminal open
  while you use HistFig in the browser.
- **Stop:** click the terminal and press **Ctrl+C** (also on macOS: Ctrl, not Cmd). Closing the
  terminal window stops it too.
- **Start again:** run `uv run histfig` again. Your figures, documents and conversations are kept.
- **Already running?** If HistFig is still running, for example in another window or after an
  accidental **Ctrl+Z** (which pauses it instead of stopping it), `uv run histfig` notices and asks
  *"Stop it and start a new one?"*. Press Enter to restart it.

## Updating

Stop HistFig (Ctrl+C), then in the HistFig folder run:

```bash
git pull           # download the newest version
uv run histfig     # start it again (uv installs any new dependencies by itself)
```

Your `data/` folder (settings, figures, documents, conversations) is not part of the repository, so
updating never touches it. To be safe, make a [backup](#backups) first.

- **"Your local changes would be overwritten"**: you edited HistFig's own files. Run `git stash`
  to set your changes aside (or `git checkout .` to throw them away), then `git pull` again.
- **Downloaded as a ZIP instead of `git clone`?** Download the new ZIP, unpack it, and move your old
  `data/` folder into the new HistFig folder.
- **Codespaces:** run the same `git pull` in the codespace's terminal.
- **Without uv:** after `git pull`, run `pip install -e .` again in the activated environment.

## Commands

| Command | What it does |
|---|---|
| `uv run histfig` | Start the app (the first time, it opens on the Settings page) |
| `uv run histfig setup` | Optional: configure in the terminal instead of the browser |
| `uv run histfig doctor` | Check that the chat and embedding models respond |
| `uv run histfig serve --public` | Read-only server to share (see below) |
| `uv run histfig --port 8080 --no-browser` | Start on another port, without opening a browser (`serve` may be left out) |

Use `--data-dir PATH` (or the `HISTFIG_DATA` environment variable) to keep data somewhere other than `./data`.

## Configuration

Everything is set on the **Settings** page and takes effect immediately. It is saved in
`data/config.toml`, a plain text file you can also edit by hand (restart HistFig afterwards):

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
model = "qwen/qwen3-embedding-4b"
batch_size = 16                          # passages per request; 1 = one by one
query_prefix = ""                        # some models need these; filled in for known ones
document_prefix = ""

[chunking]
chunk_size = 1000                        # per passage, in Chinese characters (3 English letters = 1)
overlap = 150

[retrieval]
top_k = 5                                # passages given to the model per question
min_similarity = 0.2
agent_steps = 5                          # agent search: rounds of looking things up
remove_duplicates = true                 # leave out passages that repeat a better one
duplicate_similarity = 0.95              # how similar counts as a repeat (1 = identical text only)

[rerank]                                 # optional; off by default
enabled = true
provider = "openai_compatible"           # any API with /rerank, or "sentence_transformers"
base_url = "https://openrouter.ai/api/v1"
model = "qwen/qwen3-reranker-8b"         # uses the chat key when both use the same service
candidates = 20                          # passages found by search that the reranker orders
```

**Changing the embedding model?** Vectors from different models can't be compared, so each figure
remembers the model it was built with. After a change, the Settings page offers to
**Rebuild all figures**, and each figure's page has its own **Rebuild index** button (both also apply
new chunking settings). Until then, search falls back to keyword matching.

## Prompts

The prompt tells the model how to play a figure. You can edit prompts in the app:

- **General prompts** (Settings page) work for every figure. One of them is the default.
- **Figure prompts** (on a figure's page) are only for that figure. There you can also choose which
  prompt new conversations with that figure start with.
- **Per conversation:** pick a prompt under **⚙ Options** in the chat.

Prompts can use the placeholders `{name}`, `{years}`, `{description}` and `{persona}` (the figure's
persona instructions), so one general prompt works for every figure. **Reset to built-in** in the
editor restores the original text, which lives in `src/histfig/prompts.py`.

## Simple search and agent search

Under **⚙ Options → Documents** in the chat:

- **Simple search** (default): the passages that best match the question go to the model with it.
- **Agent search**: the model looks things up itself before it answers, with these tools:
  - **search**: finds passages by meaning and keywords (it can retry with other wordings, or in
    the language of the documents);
  - **find_text**: finds passages containing exact words, e.g. names, titles or a phrase
    (alternatives separated by `|`, e.g. `阿Q|Ah Q`; shows up to 10 matches);
  - **read_around**: reads the passages just before and after a passage;
  - **finish**: ends the research with the passages to answer from (at most as many as
    **Passages per question**).

  It may also call no tool when the message needs nothing from the writings, e.g. a greeting; the
  answer then has no sources. The steps are shown above the answer and included in the export. It
  is slower and makes a few more model calls per question (at most 5 rounds by default; see
  **Agent search steps** in Settings). The model must support tool calling. If it doesn't,
  HistFig says so and uses simple search.
- **Don't use**: chat without the documents.

Answers mark what comes from a passage with its number, like a footnote. Click it to see the
passage. **Immersive** (also under ⚙ Options) hides the numbers, sources, research steps and
thinking, so the chat reads like a plain conversation.

**Export ▾** (above the chat) saves a conversation, with the full passages behind each answer, as
Markdown, plain text or a web page.

## Sharing a read-only server

To let others (students, a class, a website audience) talk to figures you prepared, without letting
them change anything:

1. Prepare everything as usual: figures, documents, prompts, models and API key. Do it on the server,
   or on your computer and then restore a backup of it on the server (see [Backups](#backups)).
2. Start it locked:

   ```bash
   uv run histfig serve --public --host 0.0.0.0 --no-browser
   ```

Visitors can chat, choose a prompt, and change temperature, passages and "show thinking". They can
pick a model only from the ones you added under **Settings → Chat model → Models**
(Browse models… → Add; one of them is the default). They can't see or change settings or the API key, and can't edit figures,
documents or prompts.
Each visitor (browser) only sees their own conversations.

```toml
[public]                 # in data/config.toml
keep_days = 14           # visitors' conversations unused this long are deleted automatically
messages_per_hour = 30   # per visitor, to protect your API budget
messages_per_hour_per_ip = 600  # per IP address, for everyone behind it together
```

The per-IP limit stops someone who keeps clearing the cookie (and so counts as a new visitor every
time). Everyone on one network, such as a class on a school's Wi-Fi, usually shares one IP address,
so raise it for a large group (0 = no limit). Behind a web server on the same machine (like the
Caddy example below), HistFig sees the visitors' real addresses. Behind one on another machine, set
the environment variable `FORWARDED_ALLOW_IPS` to that machine's address; otherwise all visitors
count as one IP.

To change something, stop the server, start it without `--public`, make the changes, and restart it
with `--public`. Your own conversations (made without `--public`) are never shown to visitors or deleted.

For HTTPS, put a web server in front, e.g. [Caddy](https://caddyserver.com) with a `Caddyfile` of:

```
histfig.example.org {
    reverse_proxy localhost:8000
}
```

(then start HistFig without `--host 0.0.0.0`, so only Caddy can reach it).

## How it works

- **Ingestion** runs in the background: extract text → split into passages at paragraph/sentence
  boundaries (Chinese and Western punctuation) → send to the embedding model in batches → store in
  SQLite. If HistFig is stopped mid-way, it continues where it left off on the next start.
- **Passage size** is counted in Chinese characters, with about three letters of English (or any
  other alphabet) counting as one character, because a character carries about as much as three
  letters. So passages hold a similar amount of text in any language: 1000 is about 1000 Chinese
  characters or 500 English words.
- **Retrieval** is hybrid: vector similarity plus keyword search (BM25), merged with reciprocal rank
  fusion. Keywords are words (jieba segments Chinese), English words are stemmed (rivers → river),
  and pairs of neighbouring words are added, so a shared phrase counts for more.
- **Duplicates** are left out of the results: of passages with the same text (spacing and case
  aside), or vectors at least `duplicate_similarity` alike, only the best ranked is kept. So the same
  book uploaded twice, say as a PDF and as a TXT, doesn't fill the results with copies. Turn it off
  with `remove_duplicates = false` (or in Settings).
- **Reranking** (optional, Settings → Reranker) adds a second step: a reranker model reads the
  question together with each of the best `candidates` passages and orders them by how well they
  answer it; the best `top_k` are used. It is more precise than search alone, and adds a few seconds
  and a small cost per question. If the reranker fails, the search order is used, with a warning.
- **Backups:** see below.

## Backups

**Settings → Download backup** saves one `.zip` file with all figures, documents (and their
passages), conversations, prompts and settings. API keys are left out of it, so it is safe to keep or
pass on. **Restore backup** replaces everything in this HistFig with the contents of such a file. It
works in any copy of HistFig (another computer, a new codespace, a server), and the API keys already set
up there are kept. The backup is checked completely before anything changes, and the data it
replaces is kept in `data/previous/` until the next restore.

On your own computer, copying the `data/` folder (while HistFig is stopped) works as a backup too.

## Development

```bash
uv sync
uv run pytest
```

The code lives in `src/histfig/`: `config.py`, `wizard.py`, `cli.py`, `db.py`, `providers/`,
`ingest/`, `retrieval/`, `server/`, and the browser UI in `static/` (plain JavaScript, no build step).
