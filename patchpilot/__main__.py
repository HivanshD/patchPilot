import os, argparse, time, json, re
from pathlib import Path
from typing import List, Dict

from .config import load_config
from .gh import pr_context, list_changed_files, create_comment, add_labels, get_repo_languages
from .lint_py import run_flake8, sarif_for_py
from .lint_js import run_eslint, run_eslint_sarif, eslint_sarif_path
from .sarif import save_sarif
from .rag import RAG
from .risk import score_risk

def detect_targets(files: List[Dict]):
    py_files = [f["filename"] for f in files if f["filename"].endswith((".py",".pyw"))]
    js_files = [f["filename"] for f in files if f["filename"].endswith((".js",".jsx",".ts",".tsx"))]
    return py_files, js_files

def truncate_comments(comments: List[str], max_n: int):
    return comments[:max_n]

def heuristic_review(files: List[Dict]) -> List[str]:
    hints = []
    for f in files:
        name = f["filename"]
        patch = f.get("patch","") or ""
        if name.endswith(".py"):
            if re.search(r"print\(", patch):
                hints.append(f"- `{name}`: Consider replacing `print()` with `logging` for library code.")
            if re.search(r"except\s*:\s*\n", patch):
                hints.append(f"- `{name}`: Avoid bare `except:`; catch specific exceptions.")
        if name.endswith((".js",".jsx",".ts",".tsx")):
            if re.search(r"\bvar\b", patch):
                hints.append(f"- `{name}`: Replace `var` with `let`/`const`.")
            if re.search(r"==[^=]", patch):
                hints.append(f"- `{name}`: Use strict equality `===` to avoid coercion.")
    return hints

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--event", help="Path to GitHub event JSON")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    t0 = time.time()
    cfg = load_config()
    repo, number, pr = pr_context()
    files = list_changed_files(repo, number)
    py_targets, js_targets = detect_targets(files)

    out_dir = Path("patchpilot/out"); out_dir.mkdir(parents=True, exist_ok=True)

    # Lint Python
    py_findings, py_sarif = [], {}
    if cfg.languages.get("python") and py_targets:
        r = run_flake8(py_targets)
        py_findings = r["findings"]
        py_sarif = sarif_for_py(py_findings)

    # Lint JS/TS
    js_findings = []
    eslint_sarif_file = None
    if cfg.languages.get("javascript") and js_targets:
        js_r = run_eslint(js_targets)
        js_findings = js_r["findings"]
        eslint_sarif_file = run_eslint_sarif(js_targets)

    # Merge SARIF
    if py_targets:
        save_sarif(py_sarif, "patchpilot/out/patchpilot.sarif.json")
    elif eslint_sarif_file:
        # If only eslint, copy its SARIF to our path
        import shutil
        shutil.copyfile(eslint_sarif_file, "patchpilot/out/patchpilot.sarif.json")
    else:
        save_sarif({"runs":[{"results":[]}],"version":"2.1.0"}, "patchpilot/out/patchpilot.sarif.json")

    # RAG over style guides
    rag = RAG(cfg.style_paths)
    # Build a short "query" context from file names and hints
    heuristic_hints = heuristic_review(files)
    query_text = "\n".join(heuristic_hints) or "general code review best practices"
    cites = rag.query(query_text, k=3)

    # Risk scoring
    risk = score_risk(files, cfg.risk.get("sensitive_paths", []), cfg.risk.get("high_change_lines", 800))
    add_labels(repo, number, [f"risk: {risk}"])

    # Compose comment
    body = [f"## PatchPilot Review\n",
            f"**Risk:** `{risk}`  •  **Files changed:** {len(files)}\n"]
    if py_findings:
        body.append(f"**Python lint:** {len(py_findings)} finding(s)")
    if js_findings:
        body.append(f"**JS/TS lint:** {len(js_findings)} finding(s)")
    if heuristic_hints:
        body.append("\n### Heuristic suggestions\n" + "\n".join(heuristic_hints[:cfg.max_comments]))
    if cites:
        body.append("\n### Cited style notes\n" + "\n".join([f"- {c[0]}  — _{c[1]}_" for c in cites]))
    body.append("\n> Note: AI suggestions are **off** unless `OPENAI_API_KEY` is provided.")

    summary = "\n".join(body)

    if not args.dry_run:
        create_comment(repo, number, summary)

    runtime = time.time() - t0
    report = {
        "repo": repo, "pr": number, "risk": risk,
        "python_findings": len(py_findings), "js_findings": len(js_findings),
        "runtime_sec": round(runtime,2), "cost_usd": 0.0
    }
    with open("patchpilot/out/patchpilot_report.json","w") as f:
        json.dump(report, f, indent=2)

if __name__ == "__main__":
    main()
