# Changelog

All notable changes to Kova Veltrix are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

---

## [0.1.0] — 2024-01-01

### Added
- Core Flask server with 20 endpoints
- KovaAI class with Ollama backend, philosophy-aware system prompt
- GameGenerator: GDScript, scene, game plan, enemy, weapon
- ConversationMemory with disk persistence
- **KnowledgeBase** — persistent inverted-index knowledge store
- **WebCrawler** — DuckDuckGo / SerpAPI / Google CSE search, BeautifulSoup extraction, background scheduler
- **SelfUpdater** — Git-based autonomous file update with validation, branch, and PR creation
- **Teacher** — routes teaching instructions to storage, web search, or file update
- KovaLoRA fine-tuning pipeline (data collection → Axolotl / llama.cpp → Ollama export)
- VoiceInput with faster-whisper and pyaudio
- Godot 4 EditorPlugin: main panel, onboarding wizard, feedback widget, asset browser, theme toggle
- 16 UI language files (EN ES FR DE ZH JA PT AR HI RU KO IT TR NL PL SV)
- Steam export script
- Linux AppImage build script
- GitHub Actions CI pipeline
- Issue templates and PR template
- MIT licence
