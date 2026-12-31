# Download Kova Veltrix

Pick your platform. No terminal needed.

---

## 🪟 Windows

**[⬇ Download for Windows (.exe)](https://github.com/noisyechos37-cyber/kova-veltrix/releases/latest/download/KovaVeltrix-Windows-Setup.exe)**

1. Download the `.exe` file above
2. Double-click it — it installs everything automatically (Python, Ollama, all packages)
3. Click **"Kova Veltrix"** on your Desktop when done

> If Windows shows a "Windows protected your PC" warning, click **More info → Run anyway**. This happens because the installer isn't code-signed yet (costs $300/year — coming in a future release).

---

## 🍎 macOS

**[⬇ Download for macOS (.dmg)](https://github.com/noisyechos37-cyber/kova-veltrix/releases/latest/download/KovaVeltrix-macOS.dmg)**

1. Download the `.dmg` file above
2. Open it — drag **Kova Veltrix** into your Applications folder
3. Open **Kova Veltrix** from Applications

> If macOS says "cannot be opened because the developer cannot be verified":  
> Right-click the app → **Open** → **Open**. This only happens the first time.

---

## 🐧 Linux

**[⬇ Download for Linux (.AppImage)](https://github.com/noisyechos37-cyber/kova-veltrix/releases/latest/download/KovaVeltrix-Linux-x86_64.AppImage)**

1. Download the `.AppImage` file above
2. Right-click it → **Properties → Permissions → Allow executing as program**  
   *(or run: `chmod +x KovaVeltrix-*.AppImage`)*
3. Double-click it to launch

Works on Ubuntu, Debian, Fedora, Arch, Mint, and most other x86_64 distros.

---

## 🎮 Godot Plugin Setup (all platforms)

After Kova Veltrix is running:

1. Open your Godot 4 project
2. Copy the `plugin/` folder from your Kova Veltrix install into your project as `addons/kova_veltrix/`
3. Go to **Project → Project Settings → Plugins**
4. Find **Kova Veltrix** and click **Enable**
5. The Kova panel appears in your editor dock — you're ready

---

## ❓ Troubleshooting

**AI is slow on first message**  
Normal — the model loads into memory on the first request. After that it's faster. A GPU speeds it up significantly.

**"Ollama is not installed" error**  
Download Ollama manually from [ollama.ai](https://ollama.ai) and install it, then restart Kova Veltrix.

**Windows Defender blocked the installer**  
Click "More info" → "Run anyway". The installer is open source — you can read every line at [github.com/noisyechos37-cyber/kova-veltrix](https://github.com/noisyechos37-cyber/kova-veltrix).

**macOS "developer cannot be verified"**  
Right-click → Open → Open. Only happens once.

**Something else**  
[Open an issue](https://github.com/noisyechos37-cyber/kova-veltrix/issues/new?template=bug_report.md) and we'll help you out.

---

## All releases

Older versions and pre-releases: [github.com/noisyechos37-cyber/kova-veltrix/releases](https://github.com/noisyechos37-cyber/kova-veltrix/releases)
