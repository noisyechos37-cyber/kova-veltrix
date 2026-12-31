# Contributing to Kova Veltrix

Thank you for helping make Kova Veltrix better. This document explains how to contribute code, translations, bug reports, and ideas.

---

## Code of Conduct

Be respectful. Critique ideas, not people. Contributions of all skill levels are welcome.

---

## Ways to Contribute

- **Bug reports** — use the [bug report template](.github/ISSUE_TEMPLATE/bug_report.md)
- **Feature requests** — use the [feature request template](.github/ISSUE_TEMPLATE/feature_request.md)
- **Code** — fix bugs, add features, improve tests
- **Translations** — add or improve a language in `languages/`
- **Documentation** — improve README, docstrings, or the wiki
- **Teaching Kova** — submit curated game-dev knowledge via `/teach` and open a PR with the entry

---

## Development Setup

```bash
git clone https://github.com/noisyechos037-cyber/kova-veltrix.git
cd kova-veltrix
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## Pull Request Guidelines

1. Fork the repo and create a branch: `git checkout -b feat/your-feature`
2. Write clear, focused commits. One logical change per commit.
3. Add or update docstrings for any public functions you change.
4. If you add a new endpoint, document it in README.md.
5. Run the CI checks locally before pushing:
   ```bash
   python -m py_compile core/*.py
   python -m pytest tests/ -q   # once tests are added
   ```
6. Open a PR against `main` using the PR template.
7. Describe *what* and *why*, not *how* — the diff shows how.

---

## Adding a Translation

1. Copy `languages/en/strings.json` to `languages/<code>/strings.json`.
2. Translate every **value** (not the keys).
3. Update `languages/<code>/README.md` with the language name.
4. Open a PR with the title `i18n: add <Language> translation`.

---

## Kova's Self-Update PRs

Kova opens PRs automatically when it updates its own files. These are labelled `ai-self-update`.
Review them carefully before merging — they are machine-generated.

---

## Licence

By contributing you agree that your contributions are licensed under the [MIT Licence](LICENSE).
