# PatchPilot — PR Reviewer

**What it does**
- Runs on every **Pull Request** (open/sync).
- **Deterministic checks**: Python (flake8) and JS/TS (eslint if present).
- **Style‑guide retrieval**: embeds `/styles/*.md`; review comments **cite** relevant rules.
- **Optional AI review**: if `OPENAI_API_KEY` is set, generates focused suggestions; otherwise uses heuristic suggestions.
- **SARIF upload**: surfaces findings in GitHub Code Scanning.
- **Risk scoring**: labels PRs as `risk: low|med|high` based on size & touched paths.
- **Metrics**: writes `patchpilot_report.json` (findings, runtime, cost) and comments a summary.

**Defaults**
- **Comment‑only** (no auto‑merge).
- **Autofix allow‑list** (formatting/minor lint only; off by default).
- **Max comments**: 15 per PR (configurable).
- **Cost cap**: $0.05/run (configurable); falls back to heuristic reviewer if exceeded/missing key.

---

## Quick Start (add to any repo)

1) Copy this folder to your target repo (or keep as a subfolder action).
2) Add the workflow below (already included here under `.github/workflows/patchpilot.yml`).

```yaml
# .github/workflows/patchpilot.yml
name: PatchPilot
on:
  pull_request:
    types: [opened, synchronize, reopened, ready_for_review]
permissions:
  contents: read
  pull-requests: write
  security-events: write
  issues: write
jobs:
  review:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.11'

      - name: Install PatchPilot deps
        run: |
          python -m pip install -U pip
          pip install -r patchpilot/requirements.txt

      - name: Optional: set up Node for eslint
        uses: actions/setup-node@v4
        with:
          node-version: 20
      - name: Install eslint if no local config
        run: |
          if [ ! -f "package.json" ]; then
            npm init -y >/dev/null 2>&1 || true
          fi
          npm i -D eslint@9
          npx eslint --version

      - name: Run PatchPilot
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          OPENAI_API_KEY: ${{ secrets.OPENAI_API_KEY }}
        run: |
          python -m patchpilot --event $GITHUB_EVENT_PATH

      - name: Upload SARIF
        if: always()
        uses: github/codeql-action/upload-sarif@v3
        with:
          sarif_file: patchpilot/out/patchpilot.sarif.json

      - name: Upload metrics artifact
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: patchpilot-report
          path: patchpilot/out/patchpilot_report.json
```

> Place a `.patchpilot.yml` at repo root to tweak behavior (max comments, cost cap, autofixes). A sample is included here.

---

## Config: `.patchpilot.yml`
```yaml
max_comments: 15
enable_autofix: false
cost_cap_usd: 0.05
languages:
  python: true
  javascript: true
style_paths:
  - styles/guide-python.md
  - styles/guide-js.md
risk:
  sensitive_paths: ["infra/", ".github/workflows/", "auth", "secrets", "payment"]
  high_change_lines: 800
```

---

## Key capabilities
- **Unified CI step**: lint, SARIF, style‑guided comments in one job.
- **Citations**: links to the exact style note that prompted a suggestion.
- **Config‑driven**: enable/disable languages, cost cap, autofix allow‑list.
- **Security**: least‑privilege token usage; comment‑only workflow by default.

## Local dev
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r patchpilot/requirements.txt
python -m patchpilot --dry-run
```
