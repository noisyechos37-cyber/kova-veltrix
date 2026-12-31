# Kova Veltrix

**AI-powered open source game engine companion for Godot 4.**

Kova Veltrix is a local-first AI assistant that lives inside the Godot editor. It generates GDScript, designs enemies and weapons, plans full games, and — uniquely — **learns continuously** from the web and from your feedback, then updates its own source files via Git.

---

## Features

| Feature | Description |
|---|---|
| 💬 **AI Chat** | Conversational game-dev partner with memory and philosophy |
| 📜 **GDScript Generator** | Describe what you need, get working GDScript 4 |
| 🏗 **Scene Generator** | Instant Godot scene structure as JSON |
| 🎮 **Game Planner** | Full design doc from a one-line concept |
| 👾 **Enemy Designer** | Stats, behaviour trees, and GDScript skeleton |
| ⚔ **Weapon Designer** | Damage, fire rate, reload — ready to drop in |
| 🎤 **Voice Input** | Speak to Kova using faster-whisper |
| 🌐 **Web Learning** | Crawls Godot docs, GDQuest, game-dev articles automatically |
| 🧠 **Knowledge Base** | Persistent, searchable store of everything Kova has learned |
| 🔄 **Self-Update** | Kova rewrites its own files and opens a PR on GitHub |
| 🌍 **16 Languages** | EN, ES, FR, DE, ZH, JA, PT, AR, HI, RU, KO, IT, TR, NL, PL, SV |
| 🎮 **Steam Export** | Automated Godot→Steam build script |
| 📦 **AppImage** | One-file Linux distribution |

---

## Download & Install

**No terminal needed — pick your platform:**

| Platform | Installer | Notes |
|---|---|---|
| 🪟 Windows | Double-click `install_windows.bat` | Needs [Python](https://python.org/downloads) + [Ollama](https://ollama.ai/download/windows) first |
| 🍎 macOS | Right-click `install_mac.command` → Open | Installs everything automatically |
| 🐧 Linux | Double-click `install_linux.sh` → Run | Supports Ubuntu, Debian, Fedora, Arch |

👉 **[Full download & setup guide](DOWNLOAD.md)**

📦 **[Download latest release (.exe / .dmg / .AppImage)](https://github.com/noisyechos37-cyber/kova-veltrix/releases/latest)** — one-click installers for every platform

---

## Quick Start (terminal)

```bash
git clone https://github.com/noisyechos037-cyber/kova-veltrix.git
cd kova-veltrix
chmod +x install.sh
./install.sh
source .venv/bin/activate
python -m core.server
```

The server starts on `http://localhost:5000`.

### Godot Plugin

```bash
mkdir -p your_godot_project/addons
ln -s $(pwd)/plugin your_godot_project/addons/kova_veltrix
```

Enable it in **Project → Project Settings → Plugins → Kova Veltrix**.

---

## Teaching Kova

You can teach Kova anything during a session and it will remember it permanently:

```bash
# Teach a fact directly
curl -s -X POST http://localhost:5000/teach \
  -H "Content-Type: application/json" \
  -d '{"instruction": "Always use CharacterBody2D for player movement in 2D games, not RigidBody2D.", "topic": "GDScript best practices"}'

# Tell Kova to research a topic on the web right now
curl -s -X POST http://localhost:5000/learn/topic \
  -H "Content-Type: application/json" \
  -d '{"topic": "Godot 4 navigation mesh 3D", "max_pages": 5}'

# Give Kova a URL to learn from
curl -s -X POST http://localhost:5000/learn/url \
  -H "Content-Type: application/json" \
  -d '{"url": "https://docs.godotengine.org/en/stable/tutorials/navigation/index.html", "topic": "navigation"}'
```

Kova also crawls the web automatically in the background every hour.

---

## Self-Update

Kova can update its own source files and push to GitHub:

1. Set `KOVA_GITHUB_TOKEN` in `.env` (a PAT with `repo` scope, belonging to Kova's own account).
2. Set `KOVA_GITHUB_REPO` to `noisyechos037-cyber/kova-veltrix`.
3. Call `/self_update` or `/teach` with an instruction like  
   *"Update the GDScript generator to always add type hints"*.

Every self-update:
- Validates syntax before writing the file
- Creates a branch `kova/self-update-<timestamp>`
- Opens a PR automatically so you can review before merging

---

## API Reference

| Endpoint | Method | Purpose |
|---|---|---|
| `/status` | GET | Engine status and knowledge stats |
| `/chat` | POST | Conversational AI |
| `/draft` | POST | Brainstorm / draft |
| `/generate/script` | POST | GDScript generation |
| `/generate/scene` | POST | Scene structure |
| `/generate/game` | POST | Full game plan |
| `/generate/enemy` | POST | Enemy design |
| `/generate/weapon` | POST | Weapon design |
| `/teach` | POST | Teach Kova directly |
| `/learn/topic` | POST | Web-search a topic now |
| `/learn/url` | POST | Crawl a specific URL |
| `/knowledge/search` | POST | Search the knowledge base |
| `/knowledge/stats` | GET | KB statistics |
| `/self_update` | POST | Update a source file |
| `/feedback` | POST | Rate a response (feeds LoRA) |
| `/voice/start` | POST | Start recording |
| `/voice/stop` | POST | Stop and transcribe |
| `/philosophy` | POST | Set AI philosophy |
| `/language` | POST | Set response language |
| `/ai_name` | POST | Rename the AI |

---

## Configuration

Copy `.env.example` to `.env` and fill in:

```env
KOVA_GITHUB_TOKEN=ghp_...        # Kova's own GitHub PAT (repo scope)
KOVA_GITHUB_REPO=noisyechos037-cyber/kova-veltrix
SERPAPI_KEY=...                   # Optional: better web search results
GOOGLE_CSE_KEY=...                # Optional: Google Custom Search
KOVA_MODEL=llama3                 # Ollama model to use
```

---

## Architecture

```
kova-veltrix/
├── core/
│   ├── server.py        Flask API server
│   ├── ai.py            KovaAI — Ollama wrapper
│   ├── generator.py     GDScript / scene / enemy / weapon generation
│   ├── memory.py        Conversation memory (persisted to disk)
│   ├── knowledge.py     Knowledge base (inverted index + entries)
│   ├── crawler.py       Web crawler & search backends
│   ├── teacher.py       Teaching router (direct / web / file update)
│   ├── self_updater.py  Git-based self-update system
│   ├── lora.py          LoRA fine-tuning pipeline
│   └── voice.py         Voice input (faster-whisper + pyaudio)
├── plugin/              Godot 4 EditorPlugin
├── languages/           16 UI translation files
├── scripts/             steam_export.py, build_appimage.sh
└── .github/             CI, issue templates, PR template
```

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). All contributions welcome.

---

## License

[MIT](LICENSE) — free for personal and commercial use.
# kova-veltrix
