# GitHub Setup Guide for Kova Veltrix

This guide covers setting up the repo, Kova's own GitHub account for self-updates, and optional Actions secrets.

---

## 1. Create the Repository

1. Go to [github.com/new](https://github.com/new).
2. Owner: `noisyechos037-cyber`, Name: `kova-veltrix`.
3. Set to **Public**.
4. Do **not** initialise with a README (we're pushing an existing repo).
5. Click **Create repository**.

---

## 2. Push the Initial Code

```bash
cd kova-veltrix
git init
git add .
git commit -m "feat: initial release of Kova Veltrix v0.1.0"
git branch -M main
git remote add origin https://github.com/noisyechos037-cyber/kova-veltrix.git
git push -u origin main
```

---

## 3. Create Kova's Own GitHub Account (for Self-Updates)

Kova needs its own GitHub identity so its autonomous commits are clearly attributed.

1. Create a new GitHub account, e.g. `kova-veltrix-ai`.
2. Log in as that account and go to **Settings → Developer settings → Personal access tokens → Tokens (classic)**.
3. Generate a token with **`repo`** scope (full repo access).
4. Copy the token — you'll only see it once.

---

## 4. Add the Token to Your Environment

Add these to your `.env` file (never commit this file):

```env
KOVA_GITHUB_TOKEN=ghp_your_kova_account_token_here
KOVA_GITHUB_REPO=noisyechos037-cyber/kova-veltrix
KOVA_GIT_EMAIL=kova-ai@kova-veltrix.dev
```

Kova will:
- Create branches named `kova/self-update-<timestamp>`
- Commit with the name **"Kova Veltrix AI"** and the email above
- Push and open a PR automatically

---

## 5. Add the Token as a GitHub Actions Secret (Optional)

If you want CI to also be able to run self-updates:

1. Go to your repo → **Settings → Secrets and variables → Actions**.
2. Click **New repository secret**.
3. Name: `KOVA_GITHUB_TOKEN`, Value: the token from step 4.

---

## 6. Set Up Branch Protection (Recommended)

Protect `main` so Kova's auto-PRs must be reviewed before merging:

1. Repo → **Settings → Branches → Add rule**.
2. Branch name pattern: `main`.
3. Enable: **Require a pull request before merging**.
4. Enable: **Require status checks to pass** (select the `test` CI job).
5. Click **Save changes**.

---

## 7. Invite Kova's Account as a Collaborator

1. Repo → **Settings → Collaborators → Add people**.
2. Add `kova-veltrix-ai` with **Write** access.

This lets Kova push branches and open PRs, but not merge to main without review.

---

## 8. Optional: SerpAPI / Google CSE for Better Web Search

Add to `.env`:
```env
SERPAPI_KEY=your_serpapi_key         # https://serpapi.com
GOOGLE_CSE_KEY=your_google_key       # https://developers.google.com/custom-search
GOOGLE_CSE_CX=your_search_engine_id
```

Without these, Kova falls back to DuckDuckGo HTML scraping (no key needed, slightly less reliable).
