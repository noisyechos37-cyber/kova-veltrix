#!/usr/bin/env bash
# Kova Veltrix — Linux installer
# Supports: Ubuntu, Debian, Fedora, Arch, openSUSE
# Double-click in your file manager or run: bash install_linux.sh

set -euo pipefail

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; CYAN='\033[0;36m'; BOLD='\033[1m'; NC='\033[0m'

info()    { echo -e "${CYAN}[Kova]${NC} $*"; }
success() { echo -e "${GREEN}[✓]${NC} $*"; }
warn()    { echo -e "${YELLOW}[!]${NC} $*"; }
error()   { echo -e "${RED}[✗]${NC} $*"; exit 1; }

clear
echo ""
echo -e "${CYAN}"
echo "  ██╗  ██╗ ██████╗ ██╗   ██╗ █████╗ "
echo "  ██║ ██╔╝██╔═══██╗██║   ██║██╔══██╗"
echo "  █████╔╝ ██║   ██║██║   ██║███████║"
echo "  ██╔═██╗ ██║   ██║╚██╗ ██╔╝██╔══██║"
echo "  ██║  ██╗╚██████╔╝ ╚████╔╝ ██║  ██║"
echo "  ╚═╝  ╚═╝ ╚═════╝   ╚═══╝  ╚═╝  ╚═╝"
echo -e "${NC}"
echo "   Veltrix Installer for Linux"
echo ""
echo "  This will install everything Kova Veltrix needs."
echo -n "  Press Enter to continue or Ctrl+C to cancel... "
read -r

cd "$(dirname "$(readlink -f "$0")")"

# ── Detect distro & package manager ──────────────────────────────────────────
info "Detecting Linux distribution..."
if command -v apt-get &>/dev/null; then
    PKG="apt"
elif command -v dnf &>/dev/null; then
    PKG="dnf"
elif command -v pacman &>/dev/null; then
    PKG="pacman"
elif command -v zypper &>/dev/null; then
    PKG="zypper"
else
    warn "Could not detect package manager. Will try to continue without installing system packages."
    PKG="unknown"
fi
success "Detected: $PKG"

# ── Install system dependencies ───────────────────────────────────────────────
info "Installing system dependencies..."
case "$PKG" in
    apt)
        sudo apt-get update -qq
        sudo apt-get install -y python3 python3-pip python3-venv curl portaudio19-dev \
            python3-dev build-essential libsndfile1 ffmpeg 2>/dev/null || true
        ;;
    dnf)
        sudo dnf install -y python3 python3-pip curl portaudio-devel \
            python3-devel gcc libsndfile ffmpeg 2>/dev/null || true
        ;;
    pacman)
        sudo pacman -Sy --noconfirm python python-pip curl portaudio \
            libsndfile ffmpeg 2>/dev/null || true
        ;;
    zypper)
        sudo zypper install -y python3 python3-pip curl portaudio-devel \
            libsndfile-devel ffmpeg 2>/dev/null || true
        ;;
esac
success "System dependencies ready."

# ── Python check ──────────────────────────────────────────────────────────────
info "Checking Python version..."
PYTHON=$(command -v python3 || command -v python)
PY_VER=$($PYTHON -c "import sys; print('%d.%d' % sys.version_info[:2])")
PY_OK=$($PYTHON -c "import sys; print(sys.version_info >= (3,10))")
if [[ "$PY_OK" != "True" ]]; then
    error "Python 3.10+ required. Found $PY_VER. Please upgrade Python and try again."
fi
success "Python $PY_VER found."

# ── Virtual environment ───────────────────────────────────────────────────────
info "Creating virtual environment..."
if [[ ! -d ".venv" ]]; then
    $PYTHON -m venv .venv
fi
# shellcheck disable=SC1091
source .venv/bin/activate
success "Virtual environment active."

# ── Python packages ───────────────────────────────────────────────────────────
info "Installing Python packages (this may take a few minutes)..."
pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
success "Python packages installed."

# ── Ollama ────────────────────────────────────────────────────────────────────
info "Checking Ollama..."
if ! command -v ollama &>/dev/null; then
    info "Installing Ollama..."
    curl -fsSL https://ollama.ai/install.sh | sh
fi
success "Ollama found: $(ollama --version)"

# Start Ollama.
if ! pgrep -x ollama &>/dev/null; then
    nohup ollama serve > /tmp/ollama.log 2>&1 &
    sleep 3
fi

# ── Pull AI model ─────────────────────────────────────────────────────────────
info "Downloading AI model (llama3 - about 4GB, one time only)..."
ollama pull llama3 || warn "Could not pull model now. Run 'ollama pull llama3' later."

# ── Desktop shortcut ──────────────────────────────────────────────────────────
info "Creating desktop shortcut..."
INSTALL_DIR="$(pwd)"
DESKTOP_FILE="$HOME/Desktop/kova-veltrix.desktop"
cat > "$DESKTOP_FILE" << DESKTOP
[Desktop Entry]
Name=Kova Veltrix
Comment=AI-powered game development studio
Exec=bash -c "cd '$INSTALL_DIR' && source .venv/bin/activate && python -m core.server"
Terminal=true
Type=Application
Categories=Development;Game;
DESKTOP
chmod +x "$DESKTOP_FILE"

# Also install to applications menu.
APPS_FILE="$HOME/.local/share/applications/kova-veltrix.desktop"
mkdir -p "$HOME/.local/share/applications"
cp "$DESKTOP_FILE" "$APPS_FILE"

# ── Run script ────────────────────────────────────────────────────────────────
cat > run_linux.sh << 'RUNNER'
#!/usr/bin/env bash
cd "$(dirname "$(readlink -f "$0")")"
source .venv/bin/activate
if ! pgrep -x ollama &>/dev/null; then
    nohup ollama serve > /tmp/ollama.log 2>&1 &
    sleep 2
fi
echo "Kova Veltrix starting on http://localhost:5000"
python -m core.server
RUNNER
chmod +x run_linux.sh

echo ""
echo -e "${GREEN}${BOLD}"
echo "  ============================================"
echo "   Installation complete!"
echo "  ============================================"
echo -e "${NC}"
echo "  To start Kova Veltrix:"
echo "  - Double-click 'Kova Veltrix' on your Desktop"
echo "  - Or run: ./run_linux.sh"
echo ""
echo "  Then open Godot 4 and enable the plugin:"
echo "  Project > Project Settings > Plugins > Kova Veltrix"
echo ""
read -p "Press Enter to close..."
