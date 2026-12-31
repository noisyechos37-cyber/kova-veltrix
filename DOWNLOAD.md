# Download Kova Veltrix

No terminal needed. Pick your operating system below.

---

## 🪟 Windows

**Step 1** — Download and install these two things first (one time only):

| What | Link | Notes |
|---|---|---|
| Python 3.11 | [python.org/downloads](https://www.python.org/downloads/) | ⚠️ Tick **"Add Python to PATH"** during install |
| Ollama | [ollama.ai/download/windows](https://ollama.ai/download/windows) | The local AI engine |

**Step 2** — [Download Kova Veltrix](https://github.com/noisyechos37-cyber/kova-veltrix/archive/refs/heads/main.zip) and unzip it anywhere (e.g. your Desktop)

**Step 3** — Open the unzipped folder and double-click **`install_windows.bat`**

**Step 4** — When it's done, double-click **`run_windows.bat`** (or the Desktop shortcut) to start Kova

---

## 🍎 macOS

**Step 1** — [Download Kova Veltrix](https://github.com/noisyechos37-cyber/kova-veltrix/archive/refs/heads/main.zip) and unzip it

**Step 2** — Right-click **`install_mac.command`** → **Open** → Click **Open** in the security popup

**Step 3** — Follow the on-screen prompts (it installs everything automatically including Homebrew, Python, and Ollama)

**Step 4** — When done, open **Kova Veltrix** from your Applications folder

> **Note:** If macOS blocks the file, go to System Settings → Privacy & Security → scroll down and click "Open Anyway"

---

## 🐧 Linux (Ubuntu / Debian / Fedora / Arch)

**Step 1** — [Download Kova Veltrix](https://github.com/noisyechos37-cyber/kova-veltrix/archive/refs/heads/main.zip) and unzip it

**Step 2** — Right-click **`install_linux.sh`** → **Run as Program**  
*(or open a terminal in the folder and run `bash install_linux.sh`)*

**Step 3** — Follow the prompts — it detects your distro and installs everything

**Step 4** — Use the **Kova Veltrix** shortcut on your Desktop to start it

---

## 🎮 Godot Plugin Setup (all platforms)

After the server is running:

1. Open your Godot 4 project
2. Copy the `plugin/` folder from Kova Veltrix into your project as `addons/kova_veltrix/`
3. Go to **Project → Project Settings → Plugins**
4. Find **Kova Veltrix** and click **Enable**
5. The Kova panel appears in your editor dock — you're ready

---

## ❓ Troubleshooting

**"Python not found" on Windows**  
Make sure you ticked "Add Python to PATH" when installing Python. If you missed it, uninstall Python and reinstall with that box ticked.

**"Cannot be opened because the developer cannot be verified" on macOS**  
Right-click the file → Open → Open. This only happens the first time.

**Ollama won't start**  
Make sure Ollama is installed, then start it manually:
- Windows: search for "Ollama" in the Start menu
- macOS: `open -a Ollama`  
- Linux: `ollama serve`

**The AI model is slow**  
The first response after startup is always slower while the model loads into memory. After that it's faster. A GPU speeds it up significantly — see [Ollama GPU setup](https://github.com/ollama/ollama/blob/main/docs/gpu.md).

**Something else**  
[Open an issue](https://github.com/noisyechos37-cyber/kova-veltrix/issues/new?template=bug_report.md) and we'll help.
