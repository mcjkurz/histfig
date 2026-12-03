# HistFig

Chat with historical figures, grounded in their own writings — running on your own computer.

Create a *figure* (say, Lu Xun or Mary Wollstonecraft) and upload their texts (**txt, md, pdf,
docx**). When you ask a question, HistFig finds the most relevant passages and gives them to a
language model, which answers in the figure's voice. Every answer cites the passages it is based on.

![Chatting with Lu Xun: the agent's research steps, then an answer with numbered citations of his writings; conversations on the left, options on the right](docs/images/chat-lu-xun.png)

> The older version of HistFig is kept in the
> [`legacy` branch](https://github.com/mcjkurz/histfig/tree/legacy).

## Install and start

You need **Python 3.11+** and **[uv](https://docs.astral.sh/uv/getting-started/installation/)**:

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Then, in a new terminal:

```bash
git clone https://github.com/mcjkurz/histfig.git histfig
cd histfig
uv run histfig     # installs what it needs, starts HistFig and opens it in your browser
```

- **Stop:** press **Ctrl+C** in that terminal (also on macOS). **Start again:** `uv run histfig`.
  Your figures, documents and conversations are kept.
- **Update:** stop it, then `git pull` and `uv run histfig`. Your data is never touched by updates.
- **No computer to install on?** Run it in the browser with GitHub Codespaces.

More: [installation details, Codespaces, updating](docs/installation.md).

## Choose your models

The first time, HistFig opens on its **Settings** page. Choose:

1. a **chat model**, which writes the answers;
2. an **embedding model**, which finds passages by meaning;
3. optionally a **reranker**, which puts the passages that best answer the question first.

For each, use **[OpenRouter](https://openrouter.ai)** (one API key for all three),
**[Ollama](https://ollama.com)** (free local models; chat and embeddings), any other API at an
address you type in (OpenAI, LM Studio, vLLM, …; with or without a key), or
**sentence-transformers** inside HistFig (embeddings and reranking; `uv sync --extra local`, ~2 GB).
You can mix them, and use any model name.

Click **Save changes**, then **Test connections**.

## Use it

1. **Figures → New figure**: a name, optionally years, a description, a portrait and persona notes.
2. **Upload texts** on the figure's page. HistFig splits them into passages and indexes them in
   the background.
3. **Chat.** Click a number in an answer to see the passage it cites. Under **⚙ Options**:
   - **Documents:** *simple search* (the default), *agent search*, where the model looks things up
     itself first, or *don't use*.
   - **Prompt, model, temperature,** and **Immersive**, which hides citations for a plain conversation.
4. **Export ▾** saves a conversation with its sources as Markdown, text or a web page.

More: [settings, prompts, search modes, sharing with students](docs/usage.md).

## Your data and backups

Everything (settings, database, uploaded files, conversations) lives in the `data/` folder.
**Settings → Download backup** saves it all in one `.zip`, without API keys. **Restore backup**
brings it back in any copy of HistFig: another computer, a new codespace, a server.

## Commands

| Command | What it does |
|---|---|
| `uv run histfig` | Start HistFig (options: `--port 8080`, `--no-browser`, `--data-dir PATH`) |
| `uv run histfig setup` | Choose the models in the terminal instead of the browser |
| `uv run histfig doctor` | Check that the models respond |
| `uv run histfig serve --public` | A read-only server for others, e.g. students ([how](docs/usage.md#sharing-a-read-only-server)) |

How the search works, and how to develop HistFig: [docs/how-it-works.md](docs/how-it-works.md).
