#!/usr/bin/env bash
# =============================================================================
# Kova Veltrix — install.sh
# Sets up the Python backend, installs Ollama, and pulls the default model.
# =============================================================================

set -euo pipefail

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; CYAN='\033[0;36m'; NC='\033[0m'

info()    { echo -e "${CYAN}[Kova]${NC} $*"; }
success() { echo -e "${GREEN}[✓]${NC} $*"; }
warn()    { echo -e "${YELLOW}[!]${NC} $*"; }
error()   { echo -e "${RED}[✗]${NC} $*"; exit 1; }

PYTHON=${PYTHON:-python3}
MODEL=${KOVA_MODEL:-llama3}
VENV_DIR=".venv"

echo ""
echo "  ██╗  ██╗ ██████╗ ██╗   ██╗ █████╗ "
echo "  ██║ ██╔╝██╔═══██╗██║   ██║██╔══██╗"
echo "  █████╔╝ ██║   ██║██║   ██║███████║"
echo "  ██╔═██╗ ██║   ██║╚██╗ ██╔╝██╔══██║"
echo "  ██║  ██╗╚██████╔╝ ╚████╔╝ ██║  ██║"
echo "  ╚═╝  ╚═╝ ╚═════╝   ╚═══╝  ╚═╝  ╚═╝"
echo "   Veltrix — AI Game Engine v0.1.0"
echo ""

# ── 1. Python version check ───────────────────────────────────────────────────
info "Checking Python version…"
PY_VERSION=$("$PYTHON" -c "import sys; print('%d.%d' % sys.version_info[:2])")
PY_MAJOR=$("$PYTHON" -c "import sys; print(sys.version_info.major)")
PY_MINOR=$("$PYTHON" -c "import sys; print(sys.version_info.minor)")
if [[ "$PY_MAJOR" -lt 3 || "$PY_MINOR" -lt 10 ]]; then
  error "Python 3.10+ required (found $PY_VERSION)."
fi
success "Python $PY_VERSION found."

# ── 2. Virtual environment ────────────────────────────────────────────────────
if [[ ! -d "$VENV_DIR" ]]; then
  info "Creating virtual environment…"
  "$PYTHON" -m venv "$VENV_DIR"
fi
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"
success "Virtual environment active."

# ── 3. Python dependencies ────────────────────────────────────────────────────
info "Installing Python dependencies…"
pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
success "Python dependencies installed."

# ── 4. Ollama ─────────────────────────────────────────────────────────────────
if ! command -v ollama &>/dev/null; then
  info "Installing Ollama…"
  curl -fsSL https://ollama.ai/install.sh | sh
else
  success "Ollama already installed: $(ollama --version)"
fi

# Start Ollama in the background if not already running.
if ! pgrep -x ollama &>/dev/null; then
  info "Starting Ollama service…"
  nohup ollama serve > /tmp/ollama.log 2>&1 &
  sleep 3
fi

# ── 5. Pull default model ─────────────────────────────────────────────────────
info "Pulling model '${MODEL}' (this may take a few minutes)…"
ollama pull "$MODEL" || warn "Could not pull model '$MODEL'. Pull it manually with: ollama pull $MODEL"
success "Model ready."

# ── 6. Godot plugin symlink hint ──────────────────────────────────────────────
echo ""
info "To install the Godot plugin, copy or symlink the 'plugin/' directory into"
info "your Godot project's 'addons/kova_veltrix/' folder:"
echo ""
echo "  mkdir -p your_project/addons"
echo "  ln -s \$(pwd)/plugin your_project/addons/kova_veltrix"
echo ""
info "Then enable it in Project → Project Settings → Plugins."

# ── 7. Environment file ───────────────────────────────────────────────────────
if [[ ! -f ".env" ]]; then
  info "Creating .env template…"
  cat > .env << 'ENV'
# Kova Veltrix environment variables
# Copy this file and fill in your values.

# Optional: set to use SerpAPI for web searches (better results)
# SERPAPI_KEY=your_key_here

# Optional: Google Custom Search
# GOOGLE_CSE_KEY=your_key_here
# GOOGLE_CSE_CX=your_cx_here

# Required for Kova's self-update / auto-commit feature:
# KOVA_GITHUB_TOKEN=ghp_your_personal_access_token
# KOVA_GITHUB_REPO=noisyechos037-cyber/kova-veltrix
# KOVA_GIT_EMAIL=kova-ai@kova-veltrix.dev

# Default model (change to mistral, codellama, phi3, etc.)
# KOVA_MODEL=llama3
ENV
  success ".env template created. Edit it to add your API keys."
fi

echo ""
success "Installation complete!"
echo ""
echo "  Start the server:  source .venv/bin/activate && python -m core.server"
echo "  Or use:            ./run.sh"
echo ""
