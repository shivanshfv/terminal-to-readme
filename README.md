# Terminal-to-README

A small tool that turns your recent shell history into a draft `README.md` — setup steps, run/build/test commands, and a short architecture summary.

I built this because I kept finishing little projects, forgetting to write a README, and then losing track of how I'd actually set them up a month later. The commands I ran in the terminal usually had everything a README needs. This tool just collects them and organizes them into the sections people expect.

## What it does

- Reads your shell history (from a file, a paste, or an upload).
- Sorts the commands into **Setup**, **Run**, **Build**, **Test**, and **Misc** using a set of pattern rules.
- Optionally generates an **Architecture Notes** section by sending the sorted commands to the local `claude` CLI.
- Renders everything as a Markdown README you can preview, download, or save directly into a project folder.

Setup/Run/Build/Test sections are produced by deterministic pattern matching, so the commands you see are pulled verbatim from your history. The only LLM-generated part is the short architecture summary.

## Quick start (local)

```bash
git clone https://github.com/<your-username>/terminal-to-readme.git
cd terminal-to-readme
make install
make run
```

Then open <http://localhost:8503>.

If you don't have `make` installed:

```bash
pip install -r requirements.txt
bash run.sh
```

To use a different port: `PORT=8600 bash run.sh`.

### Requirements

- Python 3.9 or newer
- `streamlit` (installed via `requirements.txt`)
- Optional: the [`claude`](https://claude.ai/code) CLI on your `PATH` if you want the Architecture Notes section. Without it, the tool still produces the rest of the README and skips that one section.

## Using the app

The sidebar has three input modes:

1. **Read local file** — point it at `~/.zsh_history` (the default) or any other history file on your machine.
2. **Paste** — paste a block of commands, one per line. Useful when the app is hosted somewhere and can't see your local files.
3. **Upload file** — same as paste, but with a file picker.

Then:

- Adjust the **Last N commands** slider to control how much history you want to consider.
- Use **Scope to last `cd`** if you want only the commands run inside a particular project folder.
- Add **extra exclude substrings** to drop noise (e.g. commands you don't want in the README).
- Click **Generate README**.

The output shows up in four tabs (Setup, Commands, Architecture, Full README). From the Full README tab you can download the file or, when running locally, save it directly to a path you specify.

## Hosting it on the web

Streamlit Community Cloud is the easiest option and it's free:

1. Push this repo to GitHub.
2. Go to <https://share.streamlit.io>, sign in with GitHub, and pick the repo.
3. Point it at `app.py`. That's it.

Notes when running it on the web:

- A hosted instance can't read your local `~/.zsh_history`, so visitors should use the **Paste** or **Upload** mode in the sidebar.
- A hosted instance also won't have the `claude` CLI installed, so the Architecture Notes section will be skipped. The rest of the README still works.
- It runs fine on other Streamlit-friendly hosts too — Hugging Face Spaces, Render, Railway, Fly.io — using the same `requirements.txt` and `run.sh`.

## How the pieces fit together

```
shell history (file, paste, or upload)
        │
        ▼
┌────────────────────┐
│ history_reader.py  │  parse lines, drop noise, optional cd-scope
└────────┬───────────┘
         ▼
┌────────────────────┐
│ classifier.py      │  regex rules → Setup / Run / Build / Test / Git / Misc
└────────┬───────────┘
         ▼
┌────────────────────┐    ┌──────────────────────────────┐
│ generator.py       │ ─▶ │ claude -p "<bucketed cmds>"  │  (optional)
│  builds README     │    └──────────────────────────────┘
└────────┬───────────┘
         ▼
       README.md
```

## Project layout

```
terminal-to-readme/
├── app.py                  Streamlit UI
├── history_reader.py       reads + filters history
├── classifier.py           pattern rules
├── generator.py            builds the README, calls claude CLI for arch notes
├── run.sh                  launcher (port 8503 by default)
├── Makefile                make install / make run / make clean
├── requirements.txt
├── .streamlit/config.toml
├── LICENSE
└── README.md
```

## Limitations

- **macOS / Linux only.** Windows shell history isn't supported.
- **zsh works best.** Bash history works for the plain format, but doesn't include timestamps.
- **No per-directory history.** zsh doesn't record working directory per command, so the "scope to project" feature works by finding the most recent `cd <path>` in your history. If you bounced between directories, it can over- or under-include.
- **`claude` CLI is optional.** If it isn't installed, the Architecture Notes section is skipped and the rest of the README still generates.

## License

MIT — see [LICENSE](LICENSE).
