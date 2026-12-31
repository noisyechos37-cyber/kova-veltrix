#!/usr/bin/env bash
# Kova Veltrix — Linux AppImage builder (installer edition)
# Produces a self-contained executable that runs on any x86_64 Linux.
# No install required — just download, chmod +x, and run.

set -euo pipefail

VERSION="0.1.0"
DIST_DIR="../../dist/linux"
APPDIR="./AppDir"
OUTPUT="$DIST_DIR/KovaVeltrix-${VERSION}-Linux-x86_64.AppImage"
APPIMAGETOOL_URL="https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage"
APPIMAGETOOL="./appimagetool"
REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

echo "=== Kova Veltrix Linux AppImage Builder ==="
echo "  Version : $VERSION"
echo "  Output  : $OUTPUT"
echo ""

mkdir -p "$DIST_DIR"
mkdir -p "$APPDIR/usr/bin"
mkdir -p "$APPDIR/usr/lib/kova"
mkdir -p "$APPDIR/usr/share/applications"
mkdir -p "$APPDIR/usr/share/icons/hicolor/256x256/apps"

# ── Download appimagetool ─────────────────────────────────────────────────────
if [[ ! -f "$APPIMAGETOOL" ]]; then
    echo "[1/6] Downloading appimagetool..."
    curl -L "$APPIMAGETOOL_URL" -o "$APPIMAGETOOL"
    chmod +x "$APPIMAGETOOL"
else
    echo "[1/6] appimagetool already present."
fi

# ── Bundle Python app ─────────────────────────────────────────────────────────
echo "[2/6] Bundling application..."
cp -r "$REPO_ROOT/core"      "$APPDIR/usr/lib/kova/"
cp -r "$REPO_ROOT/languages" "$APPDIR/usr/lib/kova/"
cp    "$REPO_ROOT/requirements.txt" "$APPDIR/usr/lib/kova/"

# ── Bundle Python + packages ──────────────────────────────────────────────────
echo "[3/6] Bundling Python packages..."
python3 -m venv "$APPDIR/usr/lib/kova/venv"
source "$APPDIR/usr/lib/kova/venv/bin/activate"
pip install --upgrade pip --quiet
pip install -r "$REPO_ROOT/requirements.txt" --quiet
deactivate

# ── Launcher script ───────────────────────────────────────────────────────────
echo "[4/6] Writing launcher..."
cat > "$APPDIR/usr/bin/kova-veltrix" << 'LAUNCHER'
#!/usr/bin/env bash
HERE="$(dirname "$(readlink -f "$0")")"
LIB="$HERE/../lib/kova"
export PYTHONPATH="$LIB:$LIB/venv/lib/python3.11/site-packages:$LIB/venv/lib/python3.12/site-packages"
PYTHON="$LIB/venv/bin/python"

# Install Ollama if missing.
if ! command -v ollama &>/dev/null; then
    echo "Ollama not found. Installing now..."
    curl -fsSL https://ollama.ai/install.sh | sh
fi

# Start Ollama if not running.
if ! pgrep -x ollama &>/dev/null; then
    nohup ollama serve > /tmp/ollama_kova.log 2>&1 &
    echo "Starting Ollama..."
    sleep 3
fi

# Pull model if not already downloaded.
if ! ollama list 2>/dev/null | grep -q "llama3"; then
    echo "Downloading AI model (llama3, ~4GB — one time only)..."
    ollama pull llama3
fi

echo ""
echo "  Kova Veltrix running at http://localhost:5000"
echo "  Open Godot 4 and enable the Kova Veltrix plugin."
echo "  Press Ctrl+C to stop."
echo ""

cd "$LIB"
"$PYTHON" -m core.server
LAUNCHER
chmod +x "$APPDIR/usr/bin/kova-veltrix"

# ── Desktop entry ─────────────────────────────────────────────────────────────
echo "[5/6] Writing desktop entry..."
cat > "$APPDIR/usr/share/applications/kova-veltrix.desktop" << DESKTOP
[Desktop Entry]
Name=Kova Veltrix
Comment=AI-powered game development studio
Exec=kova-veltrix
Icon=kova-veltrix
Type=Application
Categories=Development;Game;
Terminal=true
DESKTOP
cp "$APPDIR/usr/share/applications/kova-veltrix.desktop" "$APPDIR/"

# Generate placeholder icon (replace with real icon before release).
if command -v convert &>/dev/null; then
    convert -size 256x256 \
        gradient:'#1a1b2e-#7c5cbf' \
        -fill white -font DejaVu-Sans-Bold -pointsize 72 \
        -gravity Center -annotate 0 "KV" \
        "$APPDIR/usr/share/icons/hicolor/256x256/apps/kova-veltrix.png" 2>/dev/null || \
    cp "$REPO_ROOT/assets/icon.png" \
       "$APPDIR/usr/share/icons/hicolor/256x256/apps/kova-veltrix.png" 2>/dev/null || true
fi
cp "$APPDIR/usr/share/icons/hicolor/256x256/apps/kova-veltrix.png" \
   "$APPDIR/kova-veltrix.png" 2>/dev/null || true

# ── Build AppImage ────────────────────────────────────────────────────────────
echo "[6/6] Building AppImage..."
mkdir -p "$DIST_DIR"
ARCH=x86_64 "$APPIMAGETOOL" "$APPDIR" "$OUTPUT"

echo ""
echo "✓ AppImage ready: $OUTPUT"
echo ""
echo "Users can run it with:"
echo "  chmod +x KovaVeltrix-${VERSION}-Linux-x86_64.AppImage"
echo "  ./KovaVeltrix-${VERSION}-Linux-x86_64.AppImage"
