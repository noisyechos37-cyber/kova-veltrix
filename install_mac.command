#!/usr/bin/env bash
# Kova Veltrix — macOS installer
# Double-click this file in Finder to run it.
# It will open Terminal automatically.

set -euo pipefail

# Keep Terminal window open on error.
trap 'echo ""; echo "Something went wrong. See the message above."; read -p "Press Enter to close..."' ERR

clear
echo ""
echo "  ██╗  ██╗ ██████╗ ██╗   ██╗ █████╗ "
echo "  ██║ ██╔╝██╔═══██╗██║   ██║██╔══██╗"
echo "  █████╔╝ ██║   ██║██║   ██║███████║"
echo "  ██╔═██╗ ██║   ██║╚██╗ ██╔╝██╔══██║"
echo "  ██║  ██╗╚██████╔╝ ╚████╔╝ ██║  ██║"
echo "  ╚═╝  ╚═╝ ╚═════╝   ╚═══╝  ╚═╝  ╚═╝"
echo "   Veltrix Installer for macOS"
echo ""
echo "  This will install everything Kova Veltrix needs."
echo "  Press Enter to continue or Ctrl+C to cancel."
read -r

# Move to the directory where this script lives.
cd "$(dirname "$0")"

# ── 1. Xcode command line tools ───────────────────────────────────────────────
echo "[1/6] Checking command line tools..."
if ! xcode-select -p &>/dev/null; then
    echo "      Installing Xcode command line tools..."
    xcode-select --install
    echo "      Please follow the popup, then run this installer again."
    exit 0
fi
echo "      Found."

# ── 2. Homebrew ───────────────────────────────────────────────────────────────
echo "[2/6] Checking Homebrew..."
if ! command -v brew &>/dev/null; then
    echo "      Installing Homebrew..."
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
    # Add brew to PATH for Apple Silicon.
    if [[ -f /opt/homebrew/bin/brew ]]; then
        eval "$(/opt/homebrew/bin/brew shellenv)"
    fi
fi
echo "      Found."

# ── 3. Python ─────────────────────────────────────────────────────────────────
echo "[3/6] Checking Python 3.11+..."
if ! command -v python3 &>/dev/null || ! python3 -c "import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)" 2>/dev/null; then
    echo "      Installing Python via Homebrew..."
    brew install python@3.11
fi
echo "      Found: $(python3 --version)"

# ── 4. Virtual environment & packages ────────────────────────────────────────
echo "[4/6] Installing Python packages..."
if [[ ! -d ".venv" ]]; then
    python3 -m venv .venv
fi
source .venv/bin/activate
pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
echo "      Done."

# ── 5. Ollama ─────────────────────────────────────────────────────────────────
echo "[5/6] Checking Ollama..."
if ! command -v ollama &>/dev/null; then
    echo "      Installing Ollama..."
    brew install ollama
fi
echo "      Found."

# Start Ollama service.
brew services start ollama 2>/dev/null || ollama serve &>/tmp/ollama.log &
sleep 2

echo "[6/6] Downloading AI model (llama3 - about 4GB, one time only)..."
ollama pull llama3 || echo "      Could not pull model now. Run 'ollama pull llama3' later."

# ── Create launcher app ───────────────────────────────────────────────────────
LAUNCH_SCRIPT="$(pwd)/run_mac.command"
cat > "$LAUNCH_SCRIPT" << 'LAUNCHER'
#!/usr/bin/env bash
cd "$(dirname "$0")"
source .venv/bin/activate
brew services start ollama 2>/dev/null || true
sleep 1
python -m core.server
LAUNCHER
chmod +x "$LAUNCH_SCRIPT"

# Create a simple macOS app wrapper so it appears in Applications.
APP_DIR="$HOME/Applications/Kova Veltrix.app"
mkdir -p "$APP_DIR/Contents/MacOS"
cat > "$APP_DIR/Contents/MacOS/KovaVeltrix" << APPSCRIPT
#!/usr/bin/env bash
open -a Terminal "$(pwd)/run_mac.command"
APPSCRIPT
chmod +x "$APP_DIR/Contents/MacOS/KovaVeltrix"
cat > "$APP_DIR/Contents/Info.plist" << PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key><string>Kova Veltrix</string>
    <key>CFBundleExecutable</key><string>KovaVeltrix</string>
    <key>CFBundleIdentifier</key><string>dev.kova-veltrix.app</string>
    <key>CFBundleVersion</key><string>0.1.0</string>
    <key>CFBundlePackageType</key><string>APPL</string>
</dict>
</plist>
PLIST

echo ""
echo "  ============================================"
echo "   Installation complete!"
echo "  ============================================"
echo ""
echo "   To start Kova Veltrix:"
echo "   - Open 'Kova Veltrix' from your Applications folder"
echo "   - Or double-click run_mac.command in this folder"
echo ""
echo "   Then open Godot 4 and enable the plugin:"
echo "   Project > Project Settings > Plugins > Kova Veltrix"
echo ""
read -p "Press Enter to close..."
