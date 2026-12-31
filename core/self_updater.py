"""
Kova Veltrix — SelfUpdater
Allows Kova to rewrite its own source files and push those changes
to GitHub using its own dedicated Git identity.

Git identity:
  Name  : Kova Veltrix AI
  Email : kova-ai@kova-veltrix.dev   (or override via KOVA_GIT_EMAIL)
  Token : KOVA_GITHUB_TOKEN env var  (a PAT with repo scope for the kova account)
  Repo  : KOVA_GITHUB_REPO  env var  (e.g. "noisyechos037-cyber/kova-veltrix")

What it can update automatically:
  - core/generator.py  (prompt templates, as learned knowledge improves them)
  - core/ai.py         (system prompt, model defaults)
  - languages/<code>/strings.json  (new translation strings)
  - Any file explicitly passed to update_file()

Every self-update is:
  1. Validated (syntax-checked for .py, JSON-validated for .json)
  2. Committed with a descriptive message on a branch kova/self-update-<ts>
  3. Pushed — a PR is opened automatically if KOVA_GITHUB_TOKEN is set
"""

import ast
import json
import logging
import os
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Optional

import requests

log = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent
KOVA_GIT_NAME  = "Kova Veltrix AI"
KOVA_GIT_EMAIL = os.environ.get("KOVA_GIT_EMAIL", "kova-ai@kova-veltrix.dev")
KOVA_GH_TOKEN  = os.environ.get("KOVA_GITHUB_TOKEN", "")
KOVA_GH_REPO   = os.environ.get("KOVA_GITHUB_REPO", "noisyechos037-cyber/kova-veltrix")
KOVA_GH_API    = "https://api.github.com"


# ── Validation helpers ────────────────────────────────────────────────────────

def _validate_python(code: str) -> Optional[str]:
    """Return None if valid, error message if not."""
    try:
        ast.parse(code)
        return None
    except SyntaxError as exc:
        return f"Python syntax error: {exc}"


def _validate_json(text: str) -> Optional[str]:
    try:
        json.loads(text)
        return None
    except json.JSONDecodeError as exc:
        return f"JSON error: {exc}"


def _validate_file(path: Path, content: str) -> Optional[str]:
    if path.suffix == ".py":
        return _validate_python(content)
    if path.suffix == ".json":
        return _validate_json(content)
    return None  # No validation for other types.


# ── Git helpers ───────────────────────────────────────────────────────────────

def _git(*args, cwd: Path = REPO_ROOT, check: bool = True) -> subprocess.CompletedProcess:
    cmd = ["git"] + list(args)
    env = os.environ.copy()
    if KOVA_GH_TOKEN:
        # Inject token into credential helper via GIT_ASKPASS trick.
        env["GIT_TERMINAL_PROMPT"] = "0"
    result = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, env=env)
    if check and result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed:\n{result.stderr}")
    return result


def _ensure_kova_identity() -> None:
    """Set Kova's Git author identity in the local repo config."""
    _git("config", "user.name", KOVA_GIT_NAME)
    _git("config", "user.email", KOVA_GIT_EMAIL)


def _remote_url_with_token() -> str:
    token = KOVA_GH_TOKEN
    repo  = KOVA_GH_REPO
    if token:
        return f"https://{token}@github.com/{repo}.git"
    return f"https://github.com/{repo}.git"


def _ensure_remote() -> None:
    result = _git("remote", "get-url", "origin", check=False)
    if result.returncode != 0:
        _git("remote", "add", "origin", _remote_url_with_token())
    else:
        _git("remote", "set-url", "origin", _remote_url_with_token())


# ── GitHub PR helper ──────────────────────────────────────────────────────────

def _open_pr(branch: str, title: str, body: str) -> Optional[str]:
    if not KOVA_GH_TOKEN:
        log.info("No KOVA_GITHUB_TOKEN — skipping PR creation.")
        return None
    headers = {
        "Authorization": f"token {KOVA_GH_TOKEN}",
        "Accept": "application/vnd.github+json",
    }
    payload = {
        "title": title,
        "body": body,
        "head": branch,
        "base": "main",
    }
    try:
        resp = requests.post(
            f"{KOVA_GH_API}/repos/{KOVA_GH_REPO}/pulls",
            headers=headers,
            json=payload,
            timeout=15,
        )
        if resp.status_code == 201:
            pr_url = resp.json().get("html_url", "")
            log.info("PR opened: %s", pr_url)
            return pr_url
        else:
            log.warning("PR creation returned %d: %s", resp.status_code, resp.text[:200])
            return None
    except Exception as exc:
        log.error("PR creation failed: %s", exc)
        return None


# ── SelfUpdater ───────────────────────────────────────────────────────────────

class SelfUpdater:
    """
    Rewrites Kova's own files, validates them, commits, and pushes.
    Every change goes through a named branch and optionally opens a PR.
    """

    def __init__(self, repo_root: Path = REPO_ROOT):
        self.repo_root = repo_root

    # ── Public API ────────────────────────────────────────────────────────────

    def update_file(
        self,
        relative_path: str,
        new_content: str,
        reason: str,
        auto_push: bool = True,
    ) -> dict:
        """
        Replace the content of a file inside the repo, validate, commit, and push.

        Returns a result dict:
          {"success": bool, "branch": str, "pr_url": str|None, "error": str|None}
        """
        path = self.repo_root / relative_path
        if not str(path).startswith(str(self.repo_root)):
            return {"success": False, "error": "Path escapes repo root — blocked."}

        # Validate.
        err = _validate_file(path, new_content)
        if err:
            return {"success": False, "error": f"Validation failed: {err}"}

        # Keep a backup.
        backup = None
        if path.exists():
            backup = path.read_text(encoding="utf-8")
            if backup == new_content:
                return {"success": True, "branch": None, "pr_url": None, "note": "No change needed."}

        try:
            _ensure_kova_identity()
            _ensure_remote()

            ts = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
            branch = f"kova/self-update-{ts}"

            # Create and switch to branch.
            _git("checkout", "-b", branch)

            # Write file.
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(new_content, encoding="utf-8")

            # Stage and commit.
            _git("add", str(path.relative_to(self.repo_root)))
            commit_msg = (
                f"chore(ai-self-update): update {relative_path}\n\n"
                f"Reason: {reason}\n\n"
                f"This commit was authored autonomously by Kova Veltrix AI.\n"
                f"Timestamp: {datetime.utcnow().isoformat()}"
            )
            _git("commit", "-m", commit_msg)

            pr_url = None
            if auto_push and KOVA_GH_TOKEN:
                _git("push", "-u", "origin", branch)
                pr_url = _open_pr(
                    branch=branch,
                    title=f"[Kova AI] Update {relative_path}",
                    body=(
                        f"**Automated self-update by Kova Veltrix AI**\n\n"
                        f"**File:** `{relative_path}`\n\n"
                        f"**Reason:** {reason}\n\n"
                        f"*Review before merging. This change was generated autonomously.*"
                    ),
                )

            # Return to main.
            _git("checkout", "main", check=False)

            log.info("Self-update committed on branch %s.", branch)
            return {"success": True, "branch": branch, "pr_url": pr_url, "error": None}

        except Exception as exc:
            # Restore backup on failure.
            if backup is not None:
                path.write_text(backup, encoding="utf-8")
            _git("checkout", "main", check=False)
            log.error("Self-update failed: %s", exc)
            return {"success": False, "error": str(exc)}

    def update_knowledge_snapshot(self, kb_stats: dict) -> dict:
        """
        Write a machine-readable knowledge snapshot to the repo so the
        community can see what Kova has learned.
        """
        snapshot = {
            "generated_at": datetime.utcnow().isoformat(),
            "stats": kb_stats,
            "note": "Auto-generated by Kova Veltrix AI. Do not edit manually.",
        }
        content = json.dumps(snapshot, indent=2, ensure_ascii=False)
        return self.update_file(
            "knowledge_snapshot.json",
            content,
            reason="Periodic knowledge base snapshot update.",
            auto_push=True,
        )

    def patch_generator_prompts(self, new_prompts: dict, reason: str) -> dict:
        """
        Replace specific prompt template variables in core/generator.py
        based on what Kova has learned.

        new_prompts: {"_GDSCRIPT_TMPL": "...", "_ENEMY_TMPL": "...", ...}
        """
        gen_path = self.repo_root / "core" / "generator.py"
        if not gen_path.exists():
            return {"success": False, "error": "core/generator.py not found."}

        source = gen_path.read_text(encoding="utf-8")
        import re
        for var_name, new_value in new_prompts.items():
            # Replace triple-quoted string assigned to var_name.
            pattern = rf'({re.escape(var_name)}\s*=\s*""")(.*?)(""")'
            escaped = new_value.replace("\\", "\\\\")
            replacement = rf'\g<1>{escaped}\g<3>'
            source, count = re.subn(pattern, replacement, source, flags=re.DOTALL)
            if count == 0:
                log.warning("Could not find %s in generator.py", var_name)

        return self.update_file("core/generator.py", source, reason=reason)

    def add_language_strings(self, lang_code: str, new_strings: dict, reason: str) -> dict:
        """
        Merge new_strings into languages/<lang_code>/strings.json.
        """
        path = self.repo_root / "languages" / lang_code / "strings.json"
        if path.exists():
            existing = json.loads(path.read_text(encoding="utf-8"))
        else:
            existing = {"language_code": lang_code, "ui": {}}

        existing.setdefault("ui", {}).update(new_strings)
        content = json.dumps(existing, indent=2, ensure_ascii=False)
        return self.update_file(
            f"languages/{lang_code}/strings.json",
            content,
            reason=reason,
        )
