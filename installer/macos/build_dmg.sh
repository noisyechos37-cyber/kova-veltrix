#!/usr/bin/env bash
# Kova Veltrix — macOS DMG builder
# Builds a drag-to-install .dmg containing a proper .app bundle.
# Run on macOS or in a macOS GitHub Actions runner.

set -euo pipefail

VERSION="0.1.0"
APP_NAME="Kova Veltrix"
BUNDLE_ID="dev.kova-veltrix.app"
DIST_DIR="../../dist/macos"
APP_DIR="$DIST_DIR/$APP_NAME.app"
DMG_NAME="KovaVeltrix-${VERSION}-macOS"
DMG_PATH="$DIST_DIR/$DMG_NAME.dmg"
REPO_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"

echo "=== Kova Veltrix macOS DMG Builder ==="
echo "  Version : $VERSION"
echo "  Output  : $DMG_PATH"
echo ""

mkdir -p "$DIST_DIR"
mkdir -p "$APP_DIR/Contents/MacOS"
mkdir -p "$APP_DIR/Contents/Resources"
mkdir -p "$APP_DIR/Contents/Frameworks"

# ── Bundle Python + packages inside the .app ─────────────────────────────────
echo "[1/5] Bundling Python environment..."
PYTHON_BUNDLE="$APP_DIR/Contents/Resources/python_env"

# Use pyinstaller to bundle the server if available, otherwise copy venv.
if command -v pyinstaller &>/dev/null; then
    cd "$REPO_ROOT"
    pyinstaller \
        --onedir \
        --name "kova_server" \
        --distpath "$APP_DIR/Contents/Resources" \
        --add-data "core:core" \
        --add-data "languages:languages" \
        --hidden-import "flask" \
        --hidden-import "ollama" \
        --hidden-import "bs4" \
        --hidden-import "requests" \
        core/server.py
    cd -
    LAUNCH_CMD='"$DIR/../Resources/kova_server/kova_server"'
else
    # Fallback: embed a venv.
    python3 -m venv "$PYTHON_BUNDLE"
    source "$PYTHON_BUNDLE/bin/activate"
    pip install --upgrade pip --quiet
    pip install -r "$REPO_ROOT/requirements.txt" --quiet
    deactivate
    # Copy app source.
    cp -r "$REPO_ROOT/core" "$APP_DIR/Contents/Resources/"
    cp -r "$REPO_ROOT/languages" "$APP_DIR/Contents/Resources/"
    cp "$REPO_ROOT/requirements.txt" "$APP_DIR/Contents/Resources/"
    LAUNCH_CMD='"$DIR/../Resources/python_env/bin/python" -m core.server'
fi
echo "    Done."

# ── Main executable ───────────────────────────────────────────────────────────
echo "[2/5] Writing launcher..."
MACOS_EXEC="$APP_DIR/Contents/MacOS/KovaVeltrix"
cat > "$MACOS_EXEC" << EXEC
#!/usr/bin/env bash
DIR="\$(cd "\$(dirname "\$0")" && pwd)"
export PYTHONPATH="\$DIR/../Resources:\$DIR/../Resources/python_env/lib/python3.11/site-packages"

# Start Ollama if not running.
if ! pgrep -x ollama &>/dev/null; then
    if command -v ollama &>/dev/null; then
        nohup ollama serve > /tmp/ollama_kova.log 2>&1 &
        sleep 2
    else
        osascript -e 'display dialog "Ollama is not installed. Please download it from ollama.ai and try again." buttons {"OK"} default button "OK" with icon stop'
        exit 1
    fi
fi

# Launch server and open a status window.
osascript << 'AS'
tell application "Terminal"
    activate
    do script "echo 'Kova Veltrix starting...'; $LAUNCH_CMD"
end tell
AS
EXEC
chmod +x "$MACOS_EXEC"

# ── Info.plist ────────────────────────────────────────────────────────────────
echo "[3/5] Writing Info.plist..."
cat > "$APP_DIR/Contents/Info.plist" << PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key><string>$APP_NAME</string>
    <key>CFBundleDisplayName</key><string>$APP_NAME</string>
    <key>CFBundleExecutable</key><string>KovaVeltrix</string>
    <key>CFBundleIdentifier</key><string>$BUNDLE_ID</string>
    <key>CFBundleVersion</key><string>$VERSION</string>
    <key>CFBundleShortVersionString</key><string>$VERSION</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>CFBundleIconFile</key><string>AppIcon</string>
    <key>LSMinimumSystemVersion</key><string>12.0</string>
    <key>NSHighResolutionCapable</key><true/>
    <key>LSUIElement</key><false/>
    <key>NSHumanReadableCopyright</key><string>MIT Licence — Kova Veltrix Contributors</string>
</dict>
</plist>
PLIST

# ── Build DMG ─────────────────────────────────────────────────────────────────
echo "[4/5] Building DMG..."
# Install create-dmg if needed.
if ! command -v create-dmg &>/dev/null; then
    if command -v brew &>/dev/null; then
        brew install create-dmg --quiet
    else
        # Fallback: plain hdiutil DMG.
        hdiutil create \
            -volname "$APP_NAME" \
            -srcfolder "$DIST_DIR/$APP_NAME.app" \
            -ov -format UDZO \
            "$DMG_PATH"
        echo "    DMG created (basic): $DMG_PATH"
        exit 0
    fi
fi

create-dmg \
    --volname "$APP_NAME" \
    --volicon "../../assets/icon.icns" \
    --window-pos 200 120 \
    --window-size 600 400 \
    --icon-size 128 \
    --icon "$APP_NAME.app" 150 180 \
    --hide-extension "$APP_NAME.app" \
    --app-drop-link 450 180 \
    --background "../../assets/dmg_background.png" \
    "$DMG_PATH" \
    "$DIST_DIR/" || \
hdiutil create \
    -volname "$APP_NAME" \
    -srcfolder "$DIST_DIR/$APP_NAME.app" \
    -ov -format UDZO \
    "$DMG_PATH"

echo "[5/5] Done."
echo ""
echo "✓ DMG ready: $DMG_PATH"
