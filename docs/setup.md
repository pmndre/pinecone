# Setup

[Setup](setup.md) · [Configuration](configuration.md) · [Media tools](tools.md) · [Clients](clients.md) · [API](api.md) · [The app](app.md) · [Operations](operations.md)

From nothing to a running scheduler, the media server, the menu bar app and a start at login.

## The app (easiest)

Each release on GitHub has a self-contained `Pinecone-<version>.dmg`, signed and notarised for Apple silicon
and Intel (macOS 15 or later). Open it from https://github.com/pmndre/pinecone/releases, drag Pinecone to
Applications, and open it.

The app bundles the menu bar UI, the scheduler, the media server and a standalone Python runtime. Click
**Start the scheduler** (or flip the switch at the top) to install the background agents in
`~/Library/LaunchAgents/` and start both services. The first start makes `~/.pinecone/config.json` and `.env`
from the examples. Put your paths into `.env` and your models into `config.json`; the scheduler picks up
changes as you save.

In Settings, switch on "Open at login" if you want the menu bar panel after a restart. See [The app](app.md).

## From source

### The scheduler

    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
    .venv/bin/python scheduler/scheduler.py

The first start makes `~/.pinecone/` with a `config.json` and a `.env`, copied from the examples that come
with the program. Put your paths into `.env` and your models into `config.json`; the scheduler takes the
changes up as you save. Then ask for a model by the name you gave it:

    curl http://127.0.0.1:8080/v1/chat/completions \
      -H "Authorization: Bearer $(cat ~/.pinecone/internal-key.txt)" -H "Content-Type: application/json" \
      -d '{"model": "small", "messages": [{"role": "user", "content": "Hello"}]}'

To keep it running in the background and start it at login: `launchd/install.sh` (`launchd/install.sh remove` undoes it,
`launchd/install.sh scheduler` leaves the media server out). The services are installed with the path of the program's
folder: run it again after moving that folder. If you already installed working launch agents from a checkout,
`Pinecone.app` leaves them alone and talks to your checkout.

### The media server

Optional. It needs ComfyUI and mlx-audio (or whatever your tools use) installed, and the services `comfy`, `audio` and `voca` in the config; the config a first start gives you has all three.

`voca` needs nothing installed but llama.cpp, the server `LLAMA_SERVER` already names. It is the fast English
voice of `speak`, so that tool works before mlx-audio is there. Two things to know:

- llama.cpp must be from 18 November 2026 or later; an older one cannot run tiny-voca.
- Its first start downloads the model (26 MB) from Hugging Face into `~/.cache/huggingface/`. After that it starts without a network.

    .venv/bin/python media_mcp/server.py

`launchd/install.sh` starts it together with the scheduler. `curl localhost:8090/health` lists the tools it made.

### Building the app yourself

    menubar/build.sh                                   # self-contained for this Mac when uv is installed
    cp -R menubar/build/Pinecone.app /Applications/

Without `uv` (or with `--thin`), `menubar/build.sh` builds only the menu bar app using the Xcode Command Line
Tools alone.

## The GPU memory limit

`system_reserve_gb` is the one number to choose: how much the Mac keeps for itself. On Apple silicon macOS
also limits how much memory the GPU may hold, and that limit is usually too low for large models. The
scheduler raises it to "all but the reserve" when it starts and puts the macOS default back when it stops.

Changing that limit needs administrator rights once. The app asks for it (Settings, "Allow…"); without the
app, run `sudo scheduler/install-gpu-limit.sh` (`... remove` undoes it). It installs a small helper that
can do nothing but set this one limit.

`memory_budget_gb` can be given in place of `system_reserve_gb` to plan with a fixed amount; the GPU limit
is then left alone. The tests use it.

## Where things are

Everything that is yours is in `~/.pinecone/`. The program's own folder holds none of it, so the program can
be replaced, updated or moved without touching your setup. (`PINECONE_HOME` names another folder for a
scheduler and media server started by hand; the background services always use `~/.pinecone/`.)

| In `~/.pinecone/` | What |
|---|---|
| `config.json` | Your models and services, the media server's settings, and the tools it offers. The one file to edit. |
| `.env` | Paths and addresses of this Mac, used in the config as `$NAME`. |
| `internal-key.txt`, `tokens.json` | The scheduler's own key, and the access tokens you made (as hashes). |
| `logs/` | Output of the scheduler, the media server and every model server. |
| `files/` | What the media tools made, and what was uploaded to them. Deleted after `keep_days` (a week). |
| `cache/` | What models with `keep_cache` had read when they were stopped. Can be several GB. |

### Where to put models and services

Pinecone does not care where a model file or a server is: the config names each by its path, usually
through a variable in `.env`. We recommend keeping them in the same folder as the config, so that a whole
setup is in one place:

| Folder | For | Such as |
|---|---|---|
| `~/.pinecone/models/` | Model files, and the server that runs them. | `llama.cpp/`, `qwen-27b/`, `deepseek/` |
| `~/.pinecone/services/` | Everything else a tool talks to, each in its own folder with its own environment. | `ComfyUI/`, `audio/` (mlx-audio) |

    # .env
    MODELS=/Users/you/.pinecone/models
    LLAMA_SERVER=/Users/you/.pinecone/models/llama.cpp/build/bin/llama-server
    COMFY=/Users/you/.pinecone/services/ComfyUI
    AUDIO=/Users/you/.pinecone/services/audio

A config can also name them without `.env`, as `$CONFIG_DIR/services/ComfyUI`. This is only a convention:
nothing looks into these folders by itself, and a path anywhere else works the same.

An agent (Claude, Codex) that should add a model or a tool needs only `config.json`,
[Configuration](configuration.md) and [Media tools](tools.md). One that works on Pinecone itself starts with `AGENTS.md`.
