# Installation, starting and updating

[← Back to the README](../README.md)

## On your computer

Install **Python 3.11 or newer** and **[uv](https://docs.astral.sh/uv/getting-started/installation/)**,
which installs the right dependencies on Windows, macOS and Linux:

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
uv run histfig
```

For local models, also install [Ollama](https://ollama.com) and download a model with
`ollama pull <model>`. To compute embeddings or rerank inside HistFig itself, with no server,
install the optional extra with `uv sync --extra local`. It downloads PyTorch, about 2 GB.

### Without uv

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -e .
histfig
```

## Starting and stopping

- **Start:** in the HistFig folder, run `uv run histfig`. Keep the terminal open while you use
  HistFig in the browser.
- **Stop:** click the terminal and press **Ctrl+C** (on macOS too: Ctrl, not Cmd). Closing the
  terminal also stops it.
- **Already running?** If HistFig is still running, for example in another window or after an
  accidental **Ctrl+Z** (which pauses it instead of stopping it), `uv run histfig` notices and asks
  *"Stop it and start a new one?"*. Press Enter.
- **Another place for the data:** `--data-dir PATH` or the `HISTFIG_DATA` environment variable
  (default: `./data`).

## Updating

Stop HistFig, then in its folder:

```bash
git pull           # the newest version
uv run histfig     # uv installs any new dependencies by itself
```

The `data/` folder isn't part of the repository, so updating never touches it. To be safe, make a
backup first (**Settings → Download backup**).

- **"Your local changes would be overwritten":** you edited HistFig's own files. Run `git stash` to
  set your changes aside (or `git checkout .` to throw them away), then `git pull` again.
- **Downloaded as a ZIP instead of `git clone`?** Download the new ZIP, unpack it, and move your old
  `data/` folder into the new HistFig folder.
- **Without uv:** after `git pull`, run `pip install -e .` again in the activated environment.

## GitHub Codespaces (nothing to install)

A codespace is a computer in the cloud that GitHub runs for you, used in your web browser.
Personal GitHub accounts include a free monthly allowance. Codespaces have no GPU, so use an online
model service such as OpenRouter, not Ollama.

1. **Create it.** On the repository page, click **Code → Codespaces → Create codespace on main**.
   An editor opens. Wait until the setup in the terminal at the bottom has finished, which takes a
   few minutes the first time.
2. **Start HistFig:** type `uv run histfig` in the terminal.
3. **Open it.** Click **Open in Browser** in the message *"Your application running on port 8000 is
   available"*. If you missed it, open the **Ports** tab next to the terminal and click the globe
   icon next to port 8000.
4. **Choose the models** on the Settings page (OpenRouter, your API key, **Browse models…**), click
   **Save changes**, then **Test connections**.

**Coming back.** The codespace stops after about 30 minutes without use. Open
[github.com/codespaces](https://github.com/codespaces), click your codespace, and run
`uv run histfig` again. Everything you made is still there. To update, run `git pull` in its terminal.

**Keep a backup.** GitHub deletes codespaces that stay unused for a while (30 days by default), and
your data is not saved in the repository. Use **Settings → Download backup** now and then; in a new
codespace, **Restore backup** brings everything back.

A codespace's address only works for you, because you are signed in to GitHub. To let students use
your figures, see [Sharing a read-only server](usage.md#sharing-a-read-only-server).
